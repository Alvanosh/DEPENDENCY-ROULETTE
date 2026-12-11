# DEPENDENCY ROULETTE — Organizer Package

## Contents
- `source/`: player-visible app source and frontend
- `rebuild/`: hidden scheduled resolver and install worker
- `registry/internal/`: trusted baseline package 1.4.2
- `flag/`: genuine and decoy flags
- `walkthrough/`: exploit package, payload builder, walkthrough and regression solver
- `testing/`: pre-release checklist
- `ctfd/`: challenge import metadata
- `deploy/`: actual runtime Dockerfile and compose file

## Deploy
From this directory:
`docker compose -f deploy/docker-compose.yml up --build -d`

The compose file mounts the genuine flag read-only at `/run/secrets/flag`. The worker runs as an unprivileged `nightfall` user.

## Verify
Run `python3 walkthrough/solve.py`. This tests the real rebuild worker in a temporary directory without requiring Docker.

## Difficulty
1700 / Insane is the intended target. The dependency-confusion path is implemented and tested at worker level. Docker runtime and blind-player difficulty tests remain pending in the current build environment.


## Render
See `RENDER_DEPLOY.md` and `render.yaml`. Deploy the private organizer repository, not the player handout. The Render service uses a single Gunicorn worker and a persistent disk.
