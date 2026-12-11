FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    PORT=10000 REBUILD_INTERVAL=90 \
    REGISTRY_DIR=/var/data/roulette/registry \
    LOOT_PATH=/var/data/roulette/loot.json \
    ROULETTE_ROOT=/var/data/roulette \
    INTERNAL_FEED=/opt/internal-feed \
    FLAG_PATH=/var/data/roulette/flag.txt \
    MANIFEST_PATH=/srv/nightfall/requirements.txt
WORKDIR /srv/nightfall
RUN apt-get update && apt-get install -y --no-install-recommends gosu \
 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir Flask==3.0.3 gunicorn==22.0.0 setuptools==70.0.0
COPY source/app.py ./app.py
COPY source/requirements.txt ./requirements.txt
COPY source/app ./app
COPY rebuild/rebuild.py /opt/internal/rebuild.py
COPY registry/internal /opt/internal-feed
COPY deploy/start.sh /start.sh
RUN useradd --system --uid 10001 nightfall \
 && mkdir -p /var/data/roulette/registry \
 && chown -R nightfall:nogroup /srv/nightfall /var/data/roulette /opt/internal-feed /opt/internal /start.sh \
 && chmod 0755 /start.sh
EXPOSE 10000
ENTRYPOINT ["/start.sh"]
