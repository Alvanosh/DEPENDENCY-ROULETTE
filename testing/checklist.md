# Pre-release testing checklist

- [x] Rebuild interval documented as 90 seconds after service start.
- [x] UI status endpoint exposes the next rebuild countdown.
- [x] Upload endpoint validates package name and stages the ZIP only.
- [x] Upload endpoint does not execute package code.
- [x] Rebuild worker resolves manifest package against internal and staged feeds.
- [x] Higher staged version wins over the bundled internal version.
- [x] Package install hook executes only inside rebuild worker.
- [x] Worker reads flag and writes sealed artifact after execution.
- [x] Artifact endpoint returns 404 before a rebuild artifact exists.
- [x] Local regression verifies recovered flag equals organizer flag.
- [x] Decoy Pillow library is not imported or invoked by upload handler.
- [x] Registry archive extraction rejects path traversal.
- [ ] Docker image build and container smoke test (Docker unavailable in build environment).
- [ ] Blind player test and difficulty calibration.
- [ ] Verify deployment isolation and resource limits on the actual CTF host.
