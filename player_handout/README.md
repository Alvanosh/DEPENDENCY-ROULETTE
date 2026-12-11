# NIGHTFALL BUILD PIPELINE — PLAYER HANDOUT

The rebuild cycle runs every **90 seconds while the service is awake**. The countdown on the front page reports the next rebuild window. Uploads staged after a cycle are evaluated during the next cycle.

Render's Free service may spin down after inactivity. When it wakes, the process and its in-memory scheduler start again; temporary registry and artifact files are not guaranteed to survive a restart. Use the live countdown after waking the service.

This handout is source-review material. The deployed challenge image contains the private rebuild worker. Do not point package tooling at a real registry or deploy this intentionally vulnerable handout image outside a controlled CTF environment.

Flag format: `OXCODE{...}`

Start the public app locally:
```bash
docker build -t dependency-roulette .
docker run --rm -p 5000:5000 dependency-roulette
```
