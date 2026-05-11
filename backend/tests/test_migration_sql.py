from pathlib import Path


def test_migration_backfills_legacy_embeddings_into_new_tables() -> None:
    migration = Path("migrations/0001_kb_sources_kb_chunks.sql").read_text(encoding="utf-8")

    assert 'CREATE EXTENSION IF NOT EXISTS "uuid-ossp"' in migration
    assert 'CREATE EXTENSION IF NOT EXISTS "vector"' in migration
    assert "CREATE TABLE IF NOT EXISTS kb_sources" in migration
    assert "CREATE TABLE IF NOT EXISTS kb_chunks" in migration
    assert "FROM manutencion_embeddings" in migration
    assert "INSERT INTO kb_sources" in migration
    assert "INSERT INTO kb_chunks" in migration
    assert "ivfflat" not in migration


def test_case_slice_migration_creates_runtime_tables() -> None:
    migration = Path("migrations/0002_cases_and_case_evidence.sql").read_text(encoding="utf-8")

    assert "CREATE TABLE IF NOT EXISTS cases" in migration
    assert "CREATE TABLE IF NOT EXISTS case_evidence" in migration
    assert "CREATE INDEX IF NOT EXISTS idx_cases_status" in migration
    assert "CREATE INDEX IF NOT EXISTS idx_case_evidence_case" in migration


def test_case_party_structure_migration_adds_structured_identity_columns() -> None:
    migration = Path("migrations/0003_case_party_structure.sql").read_text(encoding="utf-8")

    assert "ADD COLUMN IF NOT EXISTS child_data JSONB" in migration
    assert "ADD COLUMN IF NOT EXISTS caregiver_data JSONB" in migration
    assert "ADD COLUMN IF NOT EXISTS respondent_data JSONB" in migration