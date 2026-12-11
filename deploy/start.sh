#!/bin/sh
set -eu

: "${ROULETTE_ROOT:=/tmp/roulette}"
: "${REGISTRY_DIR:=${ROULETTE_ROOT}/registry}"
: "${LOOT_PATH:=${ROULETTE_ROOT}/loot.json}"
: "${FLAG_PATH:=${ROULETTE_ROOT}/flag.txt}"
: "${REBUILD_INTERVAL:=90}"

mkdir -p "$(dirname "$LOOT_PATH")" "$REGISTRY_DIR" "$ROULETTE_ROOT"
chown -R nightfall:nogroup "$ROULETTE_ROOT"

# Render Free supplies FLAG_VALUE as a dashboard secret. Local Compose can
# instead mount a read-only Docker secret at FLAG_PATH.
if [ -n "${FLAG_VALUE:-}" ]; then
  mkdir -p "$(dirname "$FLAG_PATH")"
  printf '%s\n' "$FLAG_VALUE" > "$FLAG_PATH"
  chown nightfall:nogroup "$FLAG_PATH"
  chmod 0400 "$FLAG_PATH"
elif [ -r "$FLAG_PATH" ]; then
  : # Existing read-only mounted secret; do not chown or rewrite it.
else
  echo "No challenge secret: set FLAG_VALUE or mount a readable FLAG_PATH" >&2
  exit 1
fi
unset FLAG_VALUE

exec gosu nightfall gunicorn \
  --bind "0.0.0.0:${PORT:-10000}" \
  --workers 1 --threads 4 --timeout 60 app:app
