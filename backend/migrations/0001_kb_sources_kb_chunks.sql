BEGIN;

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";

CREATE TABLE IF NOT EXISTS kb_sources (
  id               UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  authority        TEXT NOT NULL,
  source_domain    TEXT NOT NULL,
  source_url       TEXT NOT NULL UNIQUE,
  source_title     TEXT,
  document_type    TEXT NOT NULL,
  jurisdiction     TEXT NOT NULL DEFAULT 'CO',
  filing_authority TEXT,
  effective_date   DATE,
  published_at     TIMESTAMP,
  last_crawled_at  TIMESTAMP,
  content_hash     TEXT,
  raw_text         TEXT,
  metadata         JSONB,
  ingestion_status TEXT NOT NULL DEFAULT 'pending' CHECK (ingestion_status IN ('pending','processing','processed','failed','skipped','manual_review')),
  active           BOOLEAN NOT NULL DEFAULT TRUE,
  created_at       TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at       TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS kb_chunks (
  id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  source_id   UUID NOT NULL REFERENCES kb_sources(id) ON DELETE CASCADE,
  chunk_index INTEGER NOT NULL,
  chunk       TEXT NOT NULL,
  embedding   VECTOR(3072),
  metadata    JSONB,
  created_at  TIMESTAMP NOT NULL DEFAULT NOW(),
  UNIQUE (source_id, chunk_index)
);

CREATE INDEX IF NOT EXISTS idx_kb_sources_domain
  ON kb_sources(source_domain);

CREATE INDEX IF NOT EXISTS idx_kb_sources_status
  ON kb_sources(ingestion_status);

CREATE INDEX IF NOT EXISTS idx_kb_sources_active
  ON kb_sources(active);

CREATE INDEX IF NOT EXISTS idx_kb_sources_hash
  ON kb_sources(content_hash);

CREATE INDEX IF NOT EXISTS idx_kb_chunks_source
  ON kb_chunks(source_id);

WITH legacy_sources AS (
  SELECT
    CASE
      WHEN source ~ '^https?://' THEN source
      ELSE 'legacy://manutencion_embeddings/' || md5(source)
    END AS normalized_source_url,
    CASE
      WHEN source ~ '^https?://' THEN regexp_replace(source, '^https?://([^/]+)/?.*$', '\\1')
      ELSE 'legacy.local'
    END AS normalized_source_domain,
    COALESCE(metadata->>'authority', 'LEGACY_IMPORT') AS authority,
    COALESCE(metadata->>'source_title', source) AS source_title,
    COALESCE(metadata->>'document_type', 'legacy_import') AS document_type,
    COALESCE(metadata->>'jurisdiction', 'CO') AS jurisdiction,
    metadata->>'filing_authority' AS filing_authority,
    MAX(created_at) AS last_crawled_at,
    md5(string_agg(chunk, E'\n\n' ORDER BY created_at, id::text)) AS content_hash,
    string_agg(chunk, E'\n\n' ORDER BY created_at, id::text) AS raw_text,
    jsonb_build_object(
      'legacy_table', 'manutencion_embeddings',
      'migrated_from_legacy', true
    ) AS metadata
  FROM manutencion_embeddings
  GROUP BY 1, 2, 3, 4, 5, 6, 7
)
INSERT INTO kb_sources (
  authority,
  source_domain,
  source_url,
  source_title,
  document_type,
  jurisdiction,
  filing_authority,
  last_crawled_at,
  content_hash,
  raw_text,
  metadata,
  ingestion_status,
  active
)
SELECT
  authority,
  normalized_source_domain,
  normalized_source_url,
  source_title,
  document_type,
  jurisdiction,
  filing_authority,
  last_crawled_at,
  content_hash,
  raw_text,
  metadata,
  'processed',
  TRUE
FROM legacy_sources
ON CONFLICT (source_url) DO NOTHING;

WITH legacy_chunks AS (
  SELECT
    CASE
      WHEN source ~ '^https?://' THEN source
      ELSE 'legacy://manutencion_embeddings/' || md5(source)
    END AS normalized_source_url,
    chunk,
    embedding,
    metadata,
    created_at,
    id
  FROM manutencion_embeddings
)
INSERT INTO kb_chunks (
  source_id,
  chunk_index,
  chunk,
  embedding,
  metadata
)
SELECT
  s.id,
  ROW_NUMBER() OVER (PARTITION BY lc.normalized_source_url ORDER BY lc.created_at, lc.id),
  lc.chunk,
  lc.embedding,
  COALESCE(lc.metadata, '{}'::jsonb) || jsonb_build_object('migrated_from_legacy', true)
FROM legacy_chunks lc
JOIN kb_sources s ON s.source_url = lc.normalized_source_url
ON CONFLICT (source_id, chunk_index) DO NOTHING;

COMMIT;