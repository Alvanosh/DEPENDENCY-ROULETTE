
import json
import os
import subprocess
import threading
import time
from pathlib import Path

from flask import Flask, jsonify, render_template, request

app = Flask(
    __name__,
    template_folder="app/templates",
    static_folder="app/static"
)

app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024

ROULETTE_ROOT = Path(os.environ.get("ROULETTE_ROOT", "/tmp/roulette"))
REGISTRY_DIR = Path(
    os.environ.get("REGISTRY_DIR", str(ROULETTE_ROOT / "registry"))
)
LOOT_PATH = Path(
    os.environ.get("LOOT_PATH", str(ROULETTE_ROOT / "loot.json"))
)

REBUILD_INTERVAL = int(os.environ.get("REBUILD_INTERVAL", "90"))
UPLOAD_PACKAGE = "acme-internal-utils"

ROULETTE_ROOT.mkdir(parents=True, exist_ok=True)
REGISTRY_DIR.mkdir(parents=True, exist_ok=True)

STATE = {
    "last_rebuild": None,
    "last_status": "WAITING FOR NEXT REBUILD",
    "last_error": None,
    "loot_received": False
}

START_TIME = time.time()
scheduler_lock = threading.Lock()


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/status")
def status():
    return jsonify({
        "service": "NIGHTFALL BUILD PIPELINE",
        "package": UPLOAD_PACKAGE,
        "rebuild_interval_seconds": REBUILD_INTERVAL,
        "next_rebuild_in": max(
            0,
            REBUILD_INTERVAL
            - int((time.time() - START_TIME) % REBUILD_INTERVAL)
        ),
        "last_rebuild": STATE["last_rebuild"],
        "last_status": STATE["last_status"],
        "last_error": STATE["last_error"],
        "loot_received": LOOT_PATH.exists()
    })


@app.post("/registry/upload")
def registry_upload():
    artifact = request.files.get("artifact")

    if not artifact or not artifact.filename.endswith(".zip"):
        return jsonify(
            error="Upload a .zip package artifact using field 'artifact'."
        ), 400

    import io
    import zipfile

    raw = artifact.read()

    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            metadata = json.loads(archive.read("package.json"))
    except Exception:
        return jsonify(
            error="Registry rejected malformed package archive."
        ), 400

    if metadata.get("name") != UPLOAD_PACKAGE:
        return jsonify(error="Package namespace mismatch."), 400

    version = str(metadata.get("version", "0.0.0"))

    if not version.replace(".", "").isdigit():
        return jsonify(error="Invalid version."), 400

    target = REGISTRY_DIR / f"{UPLOAD_PACKAGE}-{version}.zip"

    target.write_bytes(raw)

    app.logger.info(
        "Package staged: name=%s version=%s",
        UPLOAD_PACKAGE,
        version
    )

    return jsonify(
        message="Artifact accepted into staging feed.",
        package=UPLOAD_PACKAGE,
        version=version,
        note="The package will not execute until the next rebuild."
    ), 202


@app.get("/api/rebuild-result")
def rebuild_result():
    return jsonify({
        "found": LOOT_PATH.exists(),
        "message": (
            "A sealed build artifact is available."
            if LOOT_PATH.exists()
            else "No artifact recovered yet."
        )
    })


@app.get("/api/rebuild-artifact")
def rebuild_artifact():
    if not LOOT_PATH.exists():
        return jsonify(
            error="No sealed artifact has been produced by a rebuild yet."
        ), 404

    try:
        proof = json.loads(LOOT_PATH.read_text()).get("proof", "")
    except Exception:
        app.logger.exception("Failed to read rebuild artifact")
        return jsonify(error="Artifact is damaged."), 500

    return jsonify(artifact=proof)


def run_rebuild():
    if not scheduler_lock.acquire(blocking=False):
        app.logger.warning("Rebuild skipped: another rebuild is running")
        return

    try:
        app.logger.info("Starting scheduled rebuild")

        result = subprocess.run(
            ["python3", "/opt/internal/rebuild.py"],
            capture_output=True,
            text=True,
            timeout=35,
            env=os.environ.copy()
        )

        # Log worker output for deployment debugging.
        if result.stdout:
            app.logger.info(
                "WORKER STDOUT:\n%s",
                result.stdout[-4000:]
            )

        if result.stderr:
            if result.returncode == 0:
                app.logger.info(
                    "WORKER STDERR:\n%s",
                    result.stderr[-4000:]
                )
            else:
                app.logger.error(
                    "WORKER STDERR:\n%s",
                    result.stderr[-4000:]
                )

        STATE["last_rebuild"] = int(time.time())

        if result.returncode == 0:
            STATE["last_status"] = "COMPLETED"
            STATE["last_error"] = None

            app.logger.info("Rebuild completed successfully")
        else:
            STATE["last_status"] = "FAILED"
            STATE["last_error"] = (
                f"rebuild worker exited with code {result.returncode}"
            )

            app.logger.error(
                "Rebuild failed with exit code %s",
                result.returncode
            )

    except subprocess.TimeoutExpired:
        STATE["last_rebuild"] = int(time.time())
        STATE["last_status"] = "FAILED"
        STATE["last_error"] = "rebuild worker timed out"

        app.logger.exception("Rebuild worker timed out")

    except Exception as exc:
        STATE["last_rebuild"] = int(time.time())
        STATE["last_status"] = "FAILED"
        STATE["last_error"] = type(exc).__name__

        app.logger.exception("Unexpected scheduler failure")

    finally:
        STATE["loot_received"] = LOOT_PATH.exists()
        scheduler_lock.release()


def start_scheduler():
    def scheduler_loop():
        app.logger.info(
            "Scheduler started; interval=%s seconds",
            REBUILD_INTERVAL
        )

        while True:
            time.sleep(REBUILD_INTERVAL)
            run_rebuild()

    thread = threading.Thread(
        target=scheduler_loop,
        daemon=True,
        name="roulette-scheduler"
    )
    thread.start()


if os.environ.get("DISABLE_SCHEDULER") != "1":
    start_scheduler()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "10000")),
        threaded=True
    )

