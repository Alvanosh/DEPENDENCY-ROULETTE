#!/usr/bin/env python3
"""NIGHTFALL public challenge service.

The upload endpoint only stages ZIPs. The private scheduled worker performs
package resolution and installation. Never expose worker stdout/stderr because
an uploaded package is untrusted code.
"""
import io
import json
import logging
import os
import re
import subprocess
import threading
import time
import zipfile
from pathlib import Path

from flask import Flask, jsonify, render_template, request

app = Flask(__name__, template_folder="app/templates", static_folder="app/static")
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024

ROOT = Path(os.environ.get("ROULETTE_ROOT", "/tmp/roulette"))
REGISTRY_DIR = Path(os.environ.get("REGISTRY_DIR", str(ROOT / "registry")))
LOOT_PATH = Path(os.environ.get("LOOT_PATH", str(ROOT / "loot.json")))
STATE_PATH = ROOT / "rebuild-state.json"
REBUILD_INTERVAL = max(30, int(os.environ.get("REBUILD_INTERVAL", "90")))
UPLOAD_PACKAGE = "acme-internal-utils"
MAX_UNPACKED_BYTES = 5 * 1024 * 1024
MAX_ARCHIVE_FILES = 50

ROOT.mkdir(parents=True, exist_ok=True)
REGISTRY_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(message)s"
)
log = logging.getLogger("nightfall")

START_TIME = time.time()
STATE_LOCK = threading.Lock()
STATE = {
    "last_rebuild": None,
    "last_status": "WAITING FOR NEXT REBUILD",
    "last_error": None,
    "last_build_result": "No rebuild has run in this instance yet.",
}


def _safe_worker_state():
    """Read only non-sensitive metadata written by the private worker."""
    try:
        data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        return {
            "source": data.get("source"),
            "version": data.get("version"),
            "returncode": data.get("returncode"),
            "result": data.get("result"),
            "error_type": data.get("error_type"),
            "artifact_created": bool(data.get("artifact_created")),
        }
    except (OSError, ValueError, TypeError):
        return {}


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/status")
def status():
    elapsed = int(time.time() - START_TIME)
    next_rebuild = max(0, REBUILD_INTERVAL - (elapsed % REBUILD_INTERVAL))
    with STATE_LOCK:
        current = dict(STATE)
    return jsonify({
        "service": "NIGHTFALL BUILD PIPELINE",
        "package": UPLOAD_PACKAGE,
        "minimum_version": "1.4.2",
        "rebuild_interval_seconds": REBUILD_INTERVAL,
        "next_rebuild_in": next_rebuild,
        "instance_started_at": int(START_TIME),
        "last_rebuild": current["last_rebuild"],
        "last_status": current["last_status"],
        "last_error": current["last_error"],
        "last_build_result": current["last_build_result"],
        "artifact_available": LOOT_PATH.is_file(),
    })


@app.post("/registry/upload")
def registry_upload():
    artifact = request.files.get("artifact")
    if not artifact or not artifact.filename or not artifact.filename.lower().endswith(".zip"):
        return jsonify(error="Choose a ZIP archive and submit it in the 'artifact' field."), 400

    raw = artifact.read()
    if not raw:
        return jsonify(error="The uploaded archive is empty."), 400

    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            infos = archive.infolist()
            if len(infos) > MAX_ARCHIVE_FILES:
                return jsonify(error="Archive contains too many files."), 400
            if sum(item.file_size for item in infos) > MAX_UNPACKED_BYTES:
                return jsonify(error="Archive expands beyond the 5 MiB limit."), 400
            if "package.json" not in archive.namelist():
                return jsonify(error="A root-level package.json is required."), 400
            metadata = json.loads(archive.read("package.json"))
    except (zipfile.BadZipFile, KeyError, UnicodeDecodeError, json.JSONDecodeError, OSError):
        return jsonify(error="Registry rejected the malformed ZIP or package.json."), 400

    if metadata.get("name") != UPLOAD_PACKAGE:
        return jsonify(error=f"Package namespace mismatch. Expected {UPLOAD_PACKAGE}."), 400

    version = str(metadata.get("version", ""))
    if not re.fullmatch(r"\d+(?:\.\d+){1,3}", version):
        return jsonify(error="Version must contain two to four numeric components, e.g. 1.4.3."), 400

    target = REGISTRY_DIR / f"{UPLOAD_PACKAGE}-{version}.zip"
    target.write_bytes(raw)
    log.info("Package staged: package=%s version=%s bytes=%s", UPLOAD_PACKAGE, version, len(raw))

    return jsonify(
        message="Package accepted into the staging feed. It will be considered during the next rebuild.",
        package=UPLOAD_PACKAGE,
        version=version,
        next_step="Watch the rebuild countdown, then check the artifact status."
    ), 202


@app.get("/api/rebuild-result")
def rebuild_result():
    found = LOOT_PATH.is_file()
    return jsonify(
        found=found,
        message="A sealed artifact is available." if found else "No recovery artifact has been produced yet."
    )


@app.get("/api/rebuild-artifact")
def rebuild_artifact():
    if not LOOT_PATH.is_file():
        return jsonify(error="No sealed artifact is available yet. Wait for the next rebuild and check again."), 404
    try:
        payload = json.loads(LOOT_PATH.read_text(encoding="utf-8"))
        proof = payload.get("proof")
        if not isinstance(proof, str) or not proof:
            raise ValueError("missing proof")
    except (OSError, ValueError, json.JSONDecodeError):
        log.exception("Artifact could not be read")
        return jsonify(error="The sealed artifact is damaged. Contact the challenge organizer."), 500

    response = jsonify(artifact=proof)
    response.headers["Cache-Control"] = "no-store"
    return response


def run_rebuild():
    """Run one scheduled build and retain safe, non-secret diagnostics."""
    worker = "/opt/internal/rebuild.py"
    try:
        result = subprocess.run(
            ["python3", worker],
            capture_output=True,
            text=True,
            timeout=35,
            env=os.environ.copy(),
        )
        metadata = _safe_worker_state()
        artifact_available = LOOT_PATH.is_file()

        if result.returncode == 0 and artifact_available:
            build_result = "Build completed and a recovery artifact is available."
            status_value = "COMPLETED"
            error = None
        elif result.returncode == 0:
            build_result = "Package installation completed; no recovery artifact was produced."
            status_value = "COMPLETED — NO ARTIFACT"
            error = None
        else:
            build_result = "The scheduled build failed. The organizer has diagnostic metadata."
            status_value = "FAILED"
            error = metadata.get("error_type") or "worker returned a non-zero exit code"

        with STATE_LOCK:
            STATE.update({
                "last_rebuild": int(time.time()),
                "last_status": status_value,
                "last_error": error,
                "last_build_result": build_result,
            })

        # Log package identity and result only. Never log package stdout/stderr.
        log.info(
            "Rebuild finished status=%s source=%s version=%s returncode=%s artifact=%s",
            status_value,
            metadata.get("source", "unknown"),
            metadata.get("version", "unknown"),
            result.returncode,
            artifact_available,
        )

    except subprocess.TimeoutExpired:
        with STATE_LOCK:
            STATE.update({
                "last_rebuild": int(time.time()),
                "last_status": "FAILED",
                "last_error": "worker_timeout",
                "last_build_result": "The scheduled build exceeded its time limit.",
            })
        log.error("Rebuild failed: worker timeout")
    except Exception as exc:
        with STATE_LOCK:
            STATE.update({
                "last_rebuild": int(time.time()),
                "last_status": "FAILED",
                "last_error": type(exc).__name__,
                "last_build_result": "The scheduled build could not be completed.",
            })
        log.exception("Unexpected scheduler failure")


def _start_scheduler():
    def loop():
        log.info("Scheduler started interval_seconds=%s", REBUILD_INTERVAL)
        while True:
            time.sleep(REBUILD_INTERVAL)
            run_rebuild()

    threading.Thread(
        target=loop,
        name="dependency-roulette-scheduler",
        daemon=True,
    ).start()


if os.environ.get("DISABLE_SCHEDULER") != "1" and Path("/opt/internal/rebuild.py").is_file():
    _start_scheduler()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), threaded=True)
