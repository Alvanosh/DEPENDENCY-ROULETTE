# DEPENDENCY ROULETTE
## A03:2025 — Software Supply Chain Failures
**Difficulty:** Insane · **Points:** 1700 · **Flag:** `OXCODE{...}`

The world outside NIGHTFALL's perimeter has collapsed. The internal build pipeline is still running, rebuilding the services that keep the bunker alive.

The pipeline trusts an internal-sounding dependency namespace. You have the dependency manifest, upload handler, public application Dockerfile, and service telemetry. A rebuild is scheduled every **90 seconds while the service is running**; the countdown is displayed on the front page. Uploads staged after a rebuild are evaluated during the next cycle. The service may sleep when idle; after it wakes, use the displayed countdown rather than assuming the previous cycle continued while it was asleep.

Your task is to prove that the package trust boundary is broken and recover the flag through the build process.

### Provided handout
- `requirements.txt` — dependency manifest, including the internal package requirement
- `package.json` — auxiliary application metadata
- `Dockerfile` — public application image recipe
- `app.py` and `app/` — upload handler and frontend
- `README.md` — local handout notes

### Service
The deployed service exposes its package staging interface at `/registry/upload`. The multipart upload field is named `artifact` and accepts a ZIP package archive containing a root-level `package.json` and Python package installer metadata.

The registry accepts an artifact into staging; **uploading does not execute it**. The scheduled rebuild is the execution boundary. The service's `/api/status` endpoint reports the rebuild state, and `/api/rebuild-artifact` is the intended artifact retrieval endpoint.

### Notes
The legacy Pillow reference in `requirements.txt` is an intentional decoy. The upload route does not call Pillow.
