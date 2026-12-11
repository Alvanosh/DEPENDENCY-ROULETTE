# Render Free — Dependency Roulette

This project is configured for a Render Free Docker web service. It uses `/tmp/roulette` and does not require a persistent disk.

- Keep the organizer repository private.
- Set `FLAG_VALUE` as a secret in the Render dashboard.
- Keep one instance and one Gunicorn worker; the scheduler runs inside the web process.
- The rebuild cadence is 90 seconds while the service is awake.
- Free services may sleep after inactivity. The scheduler pauses while asleep, restarts its countdown on wake, and temporary files may be lost on restart/redeploy.
- If a player upload disappears after a restart, the player must upload again.
- Runtime logs report safe metadata only; raw package stdout/stderr is intentionally suppressed.

See `RENDER_DEPLOY.md` for deployment and verification instructions.
