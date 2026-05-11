#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE_FILE="$ROOT_DIR/docker-compose.testdb.yml"

if command -v docker-compose >/dev/null 2>&1; then
  COMPOSE_CMD=(docker-compose)
elif command -v docker >/dev/null 2>&1; then
  COMPOSE_CMD=(docker compose)
else
  echo "Docker Compose is required to bootstrap the pgvector test database." >&2
  exit 127
fi

"${COMPOSE_CMD[@]}" -f "$COMPOSE_FILE" up -d

for _ in $(seq 1 30); do
  if "${COMPOSE_CMD[@]}" -f "$COMPOSE_FILE" exec -T postgres pg_isready -U pasofirme -d pasofirme_test >/dev/null 2>&1; then
    echo "Test database is ready"
    exit 0
  fi
  sleep 2
done

echo "Test database did not become ready in time" >&2
exit 1