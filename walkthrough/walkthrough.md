# Organizer Walkthrough — Dependency Roulette

## Primary path: dependency confusion

The player-facing dependency manifest contains:

`acme-internal-utils>=1.4.2`

The internal feed contains the legitimate package at version `1.4.2`. The deployed worker merges internal-feed and staged-feed candidates and chooses the highest satisfying version. The upload endpoint accepts a package archive into the staged feed but does not execute it.

The intended exploit is to submit a higher version (the reference payload uses `9.9.9`) with matching package metadata and a Python `setup.py` install hook. The scheduled rebuild executes the selected package's install hook. The hook reads the flag from `/run/secrets/flag` and writes it to the sealed artifact location. The player retrieves it from `/api/rebuild-artifact` after the rebuild.

## Reproduction on the organizer package

```bash
python3 walkthrough/make_payload.py
curl -i -F 'artifact=@walkthrough/dependency-confusion-payload.zip' http://HOST:5000/registry/upload
# Wait for the next scheduled rebuild (maximum wait is 90 seconds).
curl http://HOST:5000/api/rebuild-artifact
```

The upload endpoint responds that the artifact is staged and will not execute until rebuild. It cannot read the flag directly. Only the scheduled worker executes the package.

## Local regression

```bash
python3 walkthrough/solve.py
```

This creates a temporary mock registry, invokes the actual rebuild worker, and checks that the flag is recovered. It does not require Docker or a live Flask server.

## Decoys

- D3: Pillow 8.4.0 appears in `requirements.txt`, but the upload route never calls Pillow. No image-processing CVE is part of the exploit path.
- D4: a fake registry-admin flag in `flag/decoys.txt`. Admin metadata is not the objective.

## Deployment

From the organizer directory:

```bash
docker compose -f deploy/docker-compose.yml up --build -d
```

The service is exposed on port 5000. Rebuild cadence is 90 seconds from process start. Do not expose this intentionally vulnerable service to the public internet beyond the isolated CTF environment.

## Difficulty calibration

The intended chain requires identifying the unpinned dependency source, understanding the staged-feed resolver, crafting a compatible package archive with an install hook, and timing the rebuild. The 1700-point / Insane label is a target; confirm with blind playtesting before the event.


## Render-specific deployment
Use the private organizer repository with `render.yaml`. The web service runs one Gunicorn worker so the in-process scheduler is not duplicated. The persistent disk is mounted at `/var/data`; staging and loot paths are under `/var/data/roulette`. The Docker image places the flag at `/run/secrets/flag`.
