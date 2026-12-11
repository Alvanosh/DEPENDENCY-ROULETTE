#!/bin/sh
set -eu

: "${FLAG_VALUE:?Set FLAG_VALUE in Render environment variables}"

mkdir -p "$(dirname "$FLAG_PATH")" "$REGISTRY_DIR" "$ROULETTE_ROOT"

chown -R nightfall:nogroup "$ROULETTE_ROOT"
printf '%s\n' "$FLAG_VALUE" > "$FLAG_PATH"
chown nightfall:nogroup "$FLAG_PATH"
chmod 0400 "$FLAG_PATH"

exec gosu nightfall gunicorn \
  --bind "0.0.0.0:${PORT:-10000}" \
  --workers 1 --threads 4 --timeout 60 app:app
