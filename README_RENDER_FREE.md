# Render Free deployment notes

See `RENDER_DEPLOY.md`. The Blueprint uses `plan: free`, no disk, and `/tmp/roulette` for staging and loot. `FLAG_VALUE` is a Render secret copied by `deploy/start.sh` into the configured `FLAG_PATH` with owner-only read permission for the unprivileged service user.

Free instances may sleep and lose temporary files. The 90-second scheduler runs only while the service process is active. The challenge must be tested on the live Free instance before the event.
