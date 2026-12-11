# Dependency Roulette — Render Free deployment

This project is configured for a Render **Free** Docker web service. It deliberately uses temporary `/tmp` storage and does not declare a persistent disk.

## Deploy
1. Keep the organizer repository private. It contains the hidden rebuild worker and organizer-only flag material.
2. Extract the organizer package and push its root contents to the private GitHub repository.
3. In Render, create a Blueprint from that repository. Confirm the service plan is **Free**.
4. Set `FLAG_VALUE` in the Render environment as a secret. Use the flag from the organizer copy; do not commit it to Git.
5. Deploy and wait for the health check.

## Free-plan behavior and limitations
- One Gunicorn worker is required because the scheduler is an in-process thread.
- Registry and loot paths live under `/tmp/roulette`.
- No persistent disk is used.
- Free services can spin down after inactivity. The scheduler does not run while the service is stopped/asleep. After wake or restart, its 90-second schedule begins again.
- `/tmp` contents are ephemeral and can disappear on restart/redeploy. Players may need to upload again after a restart. Do not promise durable artifacts on Free.

## Verify
```bash
curl -s https://YOUR-SERVICE.onrender.com/api/status
curl -i https://YOUR-SERVICE.onrender.com/api/rebuild-result
```
The status endpoint should report `rebuild_interval_seconds: 90`. The result endpoint should initially report `found: false`.

## Local regression
From the organizer project root:
```bash
python3 walkthrough/solve.py
```
This runs the actual resolver/worker against a temporary mock registry and verifies that the recovered proof matches the local organizer flag. It does not contact Render.

## Operations
Keep the GitHub repository private. Do not expose the organizer ZIP, worker, walkthrough, or flag to players. Keep only one service instance; multiple instances would have independent temporary storage and independent scheduler threads. Delete the service after the event.
