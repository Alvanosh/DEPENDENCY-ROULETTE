# Dependency Roulette — Render Free deployment

## Deploy
1. Keep the organizer repository private. It contains the hidden rebuild worker and organizer-only flag material.
2. Push the organizer project root to the private GitHub repository.
3. In Render, create or update the Docker web service from that repository. Confirm the plan is **Free**.
4. Set `FLAG_VALUE` in the Render environment as a secret. Never commit the value to Git.
5. Keep one service instance and one Gunicorn worker.
6. Deploy and wait for `/api/status` to become healthy.

## Free-plan limitations
- The service uses `/tmp/roulette`; no persistent disk is configured.
- Free services may sleep after inactivity. The scheduler runs only while the service process is awake.
- A restart/redeploy can erase staged packages and recovery artifacts. The countdown restarts after wake.
- Players are instructed to use the displayed countdown and re-upload if a restart removed their staged package.
- Run the challenge during a supervised event window and verify the live service immediately before play.

## Verify
```bash
curl -s https://YOUR-SERVICE.onrender.com/api/status
curl -s https://YOUR-SERVICE.onrender.com/api/rebuild-result
```
The status endpoint reports the package namespace, minimum version, rebuild interval, last result, and artifact availability. It does not disclose organizer-only selected package metadata.

## Diagnostics
The private worker writes safe metadata to `/tmp/roulette/rebuild-state.json`. Runtime logs include selected package source/version, return code, and artifact presence. Raw stdout/stderr from uploaded package code is not logged.

## Local regression
From the organizer project root:
```bash
python3 walkthrough/solve.py
```
This runs the actual resolver/worker against a temporary mock registry and checks the recovered proof against the organizer flag. It does not contact Render.
