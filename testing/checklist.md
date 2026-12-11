# Pre-release testing checklist

- [x] Player manifest declares `acme-internal-utils>=1.4.2`.
- [x] Internal feed contains legitimate version `1.4.2`.
- [x] Rebuild interval is documented as 90 seconds while service is awake.
- [x] UI status endpoint exposes the next rebuild countdown.
- [x] Upload endpoint validates package name and stages the ZIP only.
- [x] Upload endpoint does not execute package code.
- [x] Hidden worker reads the player dependency manifest.
- [x] Resolver merges internal and staged candidates and selects the highest satisfying version.
- [x] Package install hook executes only inside the scheduled rebuild worker.
- [x] Worker reads `FLAG_PATH` and writes the artifact to `LOOT_PATH`.
- [x] Render Free configuration uses `/tmp/roulette`, one Gunicorn worker, and no persistent disk.
- [x] Startup supports Render `FLAG_VALUE` and a read-only local Docker secret.
- [x] Local regression verifies recovered flag equals organizer flag.
- [x] Pillow decoy is not imported or invoked by the upload handler.
- [ ] Docker image build and container smoke test on a Docker-capable host.
- [ ] Live Render Free deploy smoke test after restart/spin-down.
- [ ] Blind player test and difficulty calibration.
- [ ] Verify deployment isolation, resource limits, and event-window cleanup.
