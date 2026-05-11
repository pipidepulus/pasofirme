#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ -n "${VIRTUAL_ENV:-}" ]] && [[ -x "$VIRTUAL_ENV/bin/python" ]]; then
	PYTHON_BIN="${PYTHON_BIN:-$VIRTUAL_ENV/bin/python}"
elif [[ -x "$ROOT_DIR/../.venv/bin/python" ]]; then
	PYTHON_BIN="${PYTHON_BIN:-$ROOT_DIR/../.venv/bin/python}"
else
	PYTHON_BIN="${PYTHON_BIN:-python}"
fi

RESOLVED_TEST_DATABASE_URL="$($PYTHON_BIN - <<'PY'
import os

from src.core.config import get_settings


print(os.getenv("TEST_DATABASE_URL") or os.getenv("DATABASE_URL") or get_settings().database_url)
PY
)"

if [[ -z "$RESOLVED_TEST_DATABASE_URL" ]]; then
	cat >&2 <<'EOF'
Unable to resolve a database URL for Postgres integration tests.

Define one of these variables:
	- TEST_DATABASE_URL
	- DATABASE_URL

Example:
	export TEST_DATABASE_URL=postgresql+psycopg://user:password@host:5432/database

Then run:
	./backend/scripts/run_postgres_integration_tests.sh
EOF
	exit 2
fi

export TEST_DATABASE_URL="$RESOLVED_TEST_DATABASE_URL"

"$PYTHON_BIN" - <<'PY'
import os
import sys

from sqlalchemy import create_engine, text

from src.core.database import _normalize_database_url


database_url = os.environ["TEST_DATABASE_URL"]
engine = create_engine(_normalize_database_url(database_url), future=True)

try:
		with engine.begin() as connection:
				connection.execute(text("SELECT 1"))
				connection.execute(text('CREATE EXTENSION IF NOT EXISTS "vector"'))
				connection.execute(text('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"'))
except Exception as exc:
		print(f"Unable to prepare external test database: {exc}", file=sys.stderr)
		sys.exit(1)

print("External test database is reachable and required extensions are enabled.")
PY

"$PYTHON_BIN" -m pytest -q \
	tests/test_kb_integration_pgvector.py \
	tests/test_cases_integration_postgres.py