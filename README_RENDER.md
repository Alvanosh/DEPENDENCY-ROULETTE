# Dependency Roulette — Render-ready package

This repository is prepared for Render Blueprint deployment.

**Use a paid Starter web service with a 1 GB persistent disk.** Render Free web services do not support persistent disks and their local filesystem is ephemeral, so this challenge's staging feed and recovered artifact would be lost on restart.

1. Push the contents of this directory to a private GitHub repository.
2. In Render, select New → Blueprint and connect the repository.
3. Apply `render.yaml`.
4. Set `FLAG_VALUE` to the genuine flag when prompted.
5. Wait for deploy; open the service URL and verify `/api/status`.

Read `RENDER_DEPLOY.md` for the full procedure and operational warnings.

This intentionally vulnerable CTF service executes submitted package installation code during rebuild. It is not a production service. Keep it private to the event, use no unrelated secrets, and delete it after the event.
