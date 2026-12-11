# NIGHTFALL BUILD PIPELINE — PLAYER HANDOUT

The rebuild cycle runs every **90 seconds after service start**. The countdown on the front page is synchronized with the service's next rebuild window. Uploads staged after a cycle are evaluated during the next cycle.

The challenge is intentionally isolated. Do not point package tooling at a real registry or deploy the handout Dockerfile outside a controlled CTF environment.

Start the public app locally:
```bash
docker build -t dependency-roulette .
docker run --rm -p 5000:5000 dependency-roulette
```
The public Dockerfile is a source-review handout; the deployed challenge image contains the hidden scheduler worker.

Flag format: `OXCODE{...}`
