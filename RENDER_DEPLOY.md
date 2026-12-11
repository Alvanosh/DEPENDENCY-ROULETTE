# Render deployment — Dependency Roulette

## Important: deploy the private organizer repository
This deployment image includes the hidden rebuild worker and is intentionally vulnerable to package-code execution. Keep the GitHub repository private. Do not deploy the player handout repository.

## 1. Prepare GitHub
1. Create a **private** GitHub repository.
2. Extract this ZIP and upload the contents of `DEPENDENCY_ROULETTE_ORGANIZER/` to the repository root.
3. Confirm `render.yaml` is at the repository root.
4. Commit and push to `main`.

## 2. Create the Render service
1. Open the Render Dashboard.
2. Select **New → Blueprint**.
3. Connect the private GitHub repository.
4. Render detects `render.yaml` and proposes the `dependency-roulette` service.
5. Confirm the service uses the **Starter** paid plan (persistent disks are not available on Free web services).
6. Apply the Blueprint.

## 3. Set the flag secret
When prompted for `FLAG_VALUE`, enter the genuine flag from your organizer copy (`flag/flag.txt`). If Render does not prompt during Blueprint creation, open the service's **Environment** page, add `FLAG_VALUE`, save, and redeploy.

Do not commit the flag to GitHub or paste it into `render.yaml`. The startup script writes this environment secret to the persistent service volume with restrictive file permissions.

## 4. Verify deployment
After the first deploy is live, open:
- `/` — NIGHTFALL Doomsday frontend
- `/api/status` — should report `rebuild_interval_seconds: 90`
- `/api/rebuild-result` — should initially report no artifact

The service runs one Gunicorn worker because the scheduler is started inside the app process. The attached persistent disk stores staged packages and the recovered artifact across restarts.

## 5. Player flow
1. Players inspect the provided dependency manifest and source.
2. They submit a package archive to `/registry/upload` using multipart field `artifact`.
3. The archive is staged only; the upload request does not execute it.
4. The next scheduled rebuild (90-second cadence, countdown shown in UI) resolves the dependency and runs the selected package's install hook.
5. After a successful exploit, `/api/rebuild-artifact` returns the recovered flag.

## Operations and cleanup
- Keep one service instance. Do not scale horizontally; a Render persistent disk is attached to one instance.
- Keep the repository private and do not add unrelated credentials or secrets to the container.
- Limit the event window and delete the service after the CTF.
- Rebuilds may be interrupted by a deploy/restart; the countdown restarts with the process.

## Local regression
From the extracted organizer root:
```bash
python3 walkthrough/solve.py
```
This runs the rebuild worker in a temporary local directory and verifies the flag recovery path without Docker.
