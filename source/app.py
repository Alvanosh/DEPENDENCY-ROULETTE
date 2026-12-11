import os, json, time, threading
from pathlib import Path
from flask import Flask, request, jsonify, render_template, send_from_directory

app = Flask(__name__, template_folder="app/templates", static_folder="app/static")
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024  # 1 MiB artifact cap
REGISTRY_DIR = Path(os.environ.get("REGISTRY_DIR", "/tmp/roulette/registry"))
REGISTRY_DIR.mkdir(parents=True, exist_ok=True)
START_TIME = time.time()
STATE = {"last_rebuild": None, "last_status": "WAITING FOR NEXT REBUILD", "last_error": None, "loot_received": False}
UPLOAD_PACKAGE = "acme-internal-utils"

@app.get("/")
def index():
    return render_template("index.html")

@app.get("/api/status")
def status():
    return jsonify({
        "service": "NIGHTFALL BUILD PIPELINE",
        "package": UPLOAD_PACKAGE,
        "rebuild_interval_seconds": int(os.environ.get("REBUILD_INTERVAL", "90")),
        "next_rebuild_in": max(0, int(os.environ.get("REBUILD_INTERVAL", "90")) - int((time.time()-START_TIME) % int(os.environ.get("REBUILD_INTERVAL", "90")))),
        "last_rebuild": STATE["last_rebuild"],
        "last_status": STATE["last_status"],
        "last_error": STATE["last_error"],
        "loot_received": Path(os.environ.get("LOOT_PATH", "/tmp/roulette/loot.json")).exists()
    })

@app.post("/registry/upload")
def registry_upload():
    artifact = request.files.get("artifact")
    if not artifact or not artifact.filename.endswith(".zip"):
        return jsonify(error="Upload a .zip package artifact using field 'artifact'."), 400
    # The package metadata is inspected; package install hooks are not executed here.
    import zipfile, io
    raw = artifact.read()
    try:
        zf = zipfile.ZipFile(io.BytesIO(raw))
        metadata = json.loads(zf.read("package.json"))
    except Exception:
        return jsonify(error="Registry rejected malformed package archive."), 400
    if metadata.get("name") != UPLOAD_PACKAGE:
        return jsonify(error="Package namespace mismatch."), 400
    version = str(metadata.get("version", "0.0.0"))
    if not version.replace(".", "").isdigit():
        return jsonify(error="Invalid version."), 400
    target = REGISTRY_DIR / f"{UPLOAD_PACKAGE}-{version}.zip"
    target.write_bytes(raw)
    return jsonify(message="Artifact accepted into staging feed.", package=UPLOAD_PACKAGE,
                   version=version, note="The package will not execute until the next rebuild."), 202

@app.get("/api/rebuild-result")
def rebuild_result():
    p = Path(os.environ.get("LOOT_PATH", "/tmp/roulette/loot.json"))
    return jsonify(found=p.exists(), message="A sealed build artifact is available." if p.exists() else "No artifact recovered yet.")

@app.get("/api/rebuild-artifact")
def rebuild_artifact():
    # Artifact is readable only after the scheduled rebuild has executed the staged package.
    p = Path(os.environ.get("LOOT_PATH", "/tmp/roulette/loot.json"))
    if not p.exists():
        return jsonify(error="No sealed artifact has been produced by a rebuild yet."), 404
    try:
        proof = json.loads(p.read_text()).get("proof", "")
    except Exception:
        return jsonify(error="Artifact is damaged."), 500
    return jsonify(artifact=proof)

def _start_scheduler():
    def loop():
        interval = max(30, int(os.environ.get("REBUILD_INTERVAL", "90")))
        while True:
            time.sleep(interval)
            try:
                import subprocess
                result = subprocess.run(
                    ["python3", "/opt/internal/rebuild.py"],
                    capture_output=True, text=True, timeout=35,
                    env=os.environ.copy()
                )
                STATE["last_rebuild"] = int(time.time())
                STATE["last_status"] = "COMPLETED" if result.returncode == 0 else "FAILED"
                STATE["last_error"] = None if result.returncode == 0 else f"rebuild worker exited with code {result.returncode}"
                # Do not print package stdout/stderr: an uploaded package is untrusted code
                # and could accidentally disclose the challenge secret in service logs.
                print(f"[scheduler] rebuild status={STATE['last_status']} code={result.returncode}", flush=True)
            except subprocess.TimeoutExpired:
                STATE["last_rebuild"] = int(time.time())
                STATE["last_status"] = "FAILED"
                STATE["last_error"] = "rebuild worker timed out"
                print("[scheduler] rebuild status=FAILED reason=timeout", flush=True)
            except Exception as exc:
                STATE["last_rebuild"] = int(time.time())
                STATE["last_status"] = "FAILED"
                STATE["last_error"] = type(exc).__name__
                print(f"[scheduler] rebuild status=FAILED reason={type(exc).__name__}", flush=True)
    threading.Thread(target=loop, name="dependency-roulette-scheduler", daemon=True).start()

if os.environ.get("DISABLE_SCHEDULER") != "1":
    _start_scheduler()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, threaded=True)
