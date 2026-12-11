# DEPENDENCY ROULETTE
## A03:2025 — Software Supply Chain Failures
**Difficulty:** Insane · **Points:** 1700 · **Flag:** `OXCODE{...}`

The world outside NIGHTFALL's perimeter has collapsed. The internal build pipeline is still running, blindly rebuilding the services that keep the bunker alive.

The pipeline trusts an internal-sounding dependency namespace. The dependency manifest, upload handler, and service telemetry are all you have. A rebuild happens every **90 seconds after the service starts**; the countdown is displayed on the front page. An artifact uploaded just after a rebuild will wait for the next cycle.

Your task is to prove that the package trust boundary is broken and recover the flag through the build process.

### Provided handout
- `requirements.txt` — dependency manifest
- `package.json` — auxiliary application metadata
- `Dockerfile` — public application image recipe
- `app.py` and `app/` — upload handler and Doomsday-themed frontend
- `README.md` — local handout notes

### Service
The deployed service exposes its package staging interface at `/registry/upload`. The upload field is named `artifact` and accepts a ZIP package archive. Package metadata is stored in `package.json`.

The registry accepts an artifact into staging; **uploading does not execute it**. The scheduled rebuild is the execution boundary.

### Notes
The legacy Pillow reference in `requirements.txt` is an intentional decoy. The upload route does not call Pillow.
