import os
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from src.core.config import get_settings
from src.core.database import _normalize_database_url
from src.repositories.kb_repository import KbChunkRepository
from src.repositories.kb_source_repository import KbSourceRepository
from src.schemas.kb import Authority, ImportLocalKbCorpusRequest, SearchKbRequest
from src.services.content_extraction_service import ContentExtractionService
from src.services.embedding_service import EmbeddingService
from src.services.kb_ingestion_service import KbIngestionService
from src.services.kb_service import KbService


TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL") or os.getenv("DATABASE_URL") or get_settings().database_url


@pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL is required for pgvector integration tests")
def test_pgvector_search_ranks_relevant_chunk_first():
    engine = create_engine(_normalize_database_url(TEST_DATABASE_URL), future=True)
    source_id = uuid4()
    with Session(engine) as session:
        try:
            session.execute(text('CREATE EXTENSION IF NOT EXISTS "vector"'))
            session.commit()
        except Exception as exc:  # pragma: no cover
            pytest.skip(f"pgvector extension is not available: {exc}")

        session.execute(
            text(
                """
                CREATE TEMP TABLE kb_sources (
                  id UUID PRIMARY KEY,
                  source_url TEXT NOT NULL,
                  source_title TEXT,
                  document_type TEXT NOT NULL,
                  authority TEXT NOT NULL,
                  jurisdiction TEXT NOT NULL,
                                    metadata JSONB,
                  active BOOLEAN NOT NULL DEFAULT TRUE
                )
                """
            )
        )
        session.execute(
            text(
                """
                CREATE TEMP TABLE kb_chunks (
                  id UUID PRIMARY KEY,
                                    source_id UUID NOT NULL REFERENCES kb_sources(id) ON DELETE CASCADE,
                  chunk_index INTEGER NOT NULL,
                  chunk TEXT NOT NULL,
                  embedding VECTOR(3),
                  metadata JSONB,
                  created_at TIMESTAMP NOT NULL DEFAULT NOW()
                )
                """
            )
        )
        session.execute(
            text(
                """
                INSERT INTO kb_sources (id, source_url, source_title, document_type, authority, jurisdiction, active)
                VALUES (:source_id, :source_url, :source_title, :document_type, :authority, :jurisdiction, TRUE)
                """
            ),
            {
                "source_id": str(source_id),
                "source_url": "https://www.icbf.gov.co/cargues/avance/index.html",
                "source_title": "Normativa Institucional",
                "document_type": "normativa_institucional",
                "authority": "ICBF",
                "jurisdiction": "CO",
            },
        )
        session.execute(
            text(
                """
                INSERT INTO kb_chunks (id, source_id, chunk_index, chunk, embedding, metadata)
                VALUES
                  (:chunk_id_1, :source_id, 0, 'alimentos del menor', CAST('[1,0,0]' AS vector), '{"stage":"pre_demanda","required_for":"demanda"}'::jsonb),
                  (:chunk_id_2, :source_id, 1, 'tema no relacionado', CAST('[0,1,0]' AS vector), '{"stage":"post_fallo","required_for":"seguimiento"}'::jsonb)
                """
            ),
            {
                "chunk_id_1": str(uuid4()),
                "chunk_id_2": str(uuid4()),
                "source_id": str(source_id),
            },
        )
        repository = KbChunkRepository(session)
        query = SearchKbRequest(
            query="alimentos",
            top_k=2,
            document_type="normativa_institucional",
            stage="pre_demanda",
            required_for="demanda",
            authority=Authority.ICBF,
        )
        rows = repository.search_chunks([1.0, 0.0, 0.0], query)

    assert len(rows) == 1
    assert rows[0]["chunk"] == "alimentos del menor"


@pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL is required for pgvector integration tests")
def test_pgvector_search_can_filter_out_non_matching_stage():
    engine = create_engine(_normalize_database_url(TEST_DATABASE_URL), future=True)
    source_id = uuid4()
    with Session(engine) as session:
        try:
            session.execute(text('CREATE EXTENSION IF NOT EXISTS "vector"'))
            session.commit()
        except Exception as exc:  # pragma: no cover
            pytest.skip(f"pgvector extension is not available: {exc}")

        session.execute(
            text(
                """
                CREATE TEMP TABLE kb_sources (
                  id UUID PRIMARY KEY,
                  source_url TEXT NOT NULL,
                  source_title TEXT,
                  document_type TEXT NOT NULL,
                  authority TEXT NOT NULL,
                  jurisdiction TEXT NOT NULL,
                                    metadata JSONB,
                  active BOOLEAN NOT NULL DEFAULT TRUE
                )
                """
            )
        )
        session.execute(
            text(
                """
                CREATE TEMP TABLE kb_chunks (
                  id UUID PRIMARY KEY,
                  source_id UUID NOT NULL REFERENCES kb_sources(id) ON DELETE CASCADE,
                  chunk_index INTEGER NOT NULL,
                  chunk TEXT NOT NULL,
                  embedding VECTOR(3),
                  metadata JSONB,
                  created_at TIMESTAMP NOT NULL DEFAULT NOW()
                )
                """
            )
        )
        session.execute(
            text(
                """
                INSERT INTO kb_sources (id, source_url, source_title, document_type, authority, jurisdiction, active)
                VALUES (:source_id, :source_url, :source_title, :document_type, :authority, :jurisdiction, TRUE)
                """
            ),
            {
                "source_id": str(source_id),
                "source_url": "https://www.icbf.gov.co/cargues/avance/index.html",
                "source_title": "Normativa Institucional",
                "document_type": "normativa_institucional",
                "authority": "ICBF",
                "jurisdiction": "CO",
            },
        )
        session.execute(
            text(
                """
                INSERT INTO kb_chunks (id, source_id, chunk_index, chunk, embedding, metadata)
                VALUES (:chunk_id, :source_id, 0, 'alimentos del menor', CAST('[1,0,0]' AS vector), '{"stage":"post_fallo","required_for":"seguimiento"}'::jsonb)
                """
            ),
            {
                "chunk_id": str(uuid4()),
                "source_id": str(source_id),
            },
        )
        repository = KbChunkRepository(session)
        query = SearchKbRequest(
            query="alimentos",
            top_k=2,
            document_type="normativa_institucional",
            stage="pre_demanda",
            required_for="demanda",
            authority=Authority.ICBF,
        )
        rows = repository.search_chunks([1.0, 0.0, 0.0], query)

    assert rows == []


@pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL is required for pgvector integration tests")
def test_pgvector_search_keeps_generic_chunks_when_filters_are_requested():
    engine = create_engine(_normalize_database_url(TEST_DATABASE_URL), future=True)
    source_id = uuid4()
    with Session(engine) as session:
        try:
            session.execute(text('CREATE EXTENSION IF NOT EXISTS "vector"'))
            session.commit()
        except Exception as exc:  # pragma: no cover
            pytest.skip(f"pgvector extension is not available: {exc}")

        session.execute(
            text(
                """
                CREATE TEMP TABLE kb_sources (
                  id UUID PRIMARY KEY,
                  source_url TEXT NOT NULL,
                  source_title TEXT,
                  document_type TEXT NOT NULL,
                  authority TEXT NOT NULL,
                  jurisdiction TEXT NOT NULL,
                                    metadata JSONB,
                  active BOOLEAN NOT NULL DEFAULT TRUE
                )
                """
            )
        )
        session.execute(
            text(
                """
                CREATE TEMP TABLE kb_chunks (
                  id UUID PRIMARY KEY,
                  source_id UUID NOT NULL REFERENCES kb_sources(id) ON DELETE CASCADE,
                  chunk_index INTEGER NOT NULL,
                  chunk TEXT NOT NULL,
                  embedding VECTOR(3),
                  metadata JSONB,
                  created_at TIMESTAMP NOT NULL DEFAULT NOW()
                )
                """
            )
        )
        session.execute(
            text(
                """
                INSERT INTO kb_sources (id, source_url, source_title, document_type, authority, jurisdiction, active)
                VALUES (:source_id, :source_url, :source_title, :document_type, :authority, :jurisdiction, TRUE)
                """
            ),
            {
                "source_id": str(source_id),
                "source_url": "https://www.icbf.gov.co/cargues/avance/index.html",
                "source_title": "Normativa Institucional",
                "document_type": "normativa_institucional",
                "authority": "ICBF",
                "jurisdiction": "CO",
            },
        )
        session.execute(
            text(
                """
                INSERT INTO kb_chunks (id, source_id, chunk_index, chunk, embedding, metadata)
                VALUES (:chunk_id, :source_id, 0, 'alimentos del menor', CAST('[1,0,0]' AS vector), '{}'::jsonb)
                """
            ),
            {
                "chunk_id": str(uuid4()),
                "source_id": str(source_id),
            },
        )
        repository = KbChunkRepository(session)
        query = SearchKbRequest(
            query="alimentos",
            top_k=2,
            document_type="normativa_institucional",
            stage="pre_demanda",
            required_for="demanda",
            authority=Authority.ICBF,
        )
        rows = repository.search_chunks([1.0, 0.0, 0.0], query)

    assert len(rows) == 1
    assert rows[0]["chunk"] == "alimentos del menor"


@pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL is required for pgvector integration tests")
def test_local_corpus_import_populates_and_searches_real_pdf():
    repo_root = Path(__file__).resolve().parents[2]
    kb_file = repo_root / "KB" / "Ley_2220_de_2022.pdf"
    if not kb_file.exists():  # pragma: no cover
        pytest.skip("Local KB corpus file is not available")

    engine = create_engine(_normalize_database_url(TEST_DATABASE_URL), future=True)
    with Session(engine) as session:
        try:
            session.execute(text('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"'))
            session.execute(text('CREATE EXTENSION IF NOT EXISTS "vector"'))
            session.commit()
        except Exception as exc:  # pragma: no cover
            pytest.skip(f"Required PostgreSQL extensions are not available: {exc}")

        session.execute(
            text(
                """
                CREATE TEMP TABLE kb_sources (
                  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                  authority TEXT NOT NULL,
                  source_domain TEXT NOT NULL,
                  source_url TEXT NOT NULL UNIQUE,
                  source_title TEXT,
                  document_type TEXT NOT NULL,
                  jurisdiction TEXT NOT NULL DEFAULT 'CO',
                  filing_authority TEXT,
                  effective_date DATE,
                  published_at TIMESTAMP,
                  last_crawled_at TIMESTAMP,
                  content_hash TEXT,
                  raw_text TEXT,
                  metadata JSONB,
                  ingestion_status TEXT NOT NULL DEFAULT 'pending',
                  active BOOLEAN NOT NULL DEFAULT TRUE,
                  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
                  updated_at TIMESTAMP NOT NULL DEFAULT NOW()
                )
                """
            )
        )
        session.execute(
            text(
                """
                CREATE TEMP TABLE kb_chunks (
                  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                  source_id UUID NOT NULL REFERENCES kb_sources(id) ON DELETE CASCADE,
                  chunk_index INTEGER NOT NULL,
                  chunk TEXT NOT NULL,
                  embedding VECTOR(3072),
                  metadata JSONB,
                  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
                  UNIQUE (source_id, chunk_index)
                )
                """
            )
        )
        session.commit()

        settings = get_settings().model_copy(
            update={
                "openai_api_key": None,
                "kb_local_seed_directory": repo_root / "KB",
            }
        )
        source_repository = KbSourceRepository(session)
        chunk_repository = KbChunkRepository(session)
        kb_service = KbService(source_repository, chunk_repository, EmbeddingService(settings))
        ingestion_service = KbIngestionService(
            settings,
            source_repository,
            kb_service,
            ContentExtractionService(),
        )

        import_response = ingestion_service.import_local_corpus(
            ImportLocalKbCorpusRequest(
                directory="KB/",
                files=["Ley_2220_de_2022.pdf"],
                reindex_existing=False,
            )
        )

        assert import_response.scheduled == 1
        assert import_response.processed == 1

        results = kb_service.search_kb(
            SearchKbRequest(
                query="conciliacion en derecho de familia",
                top_k=3,
                document_type="ley_especial",
                authority=Authority.CONGRESO_REPUBLICA,
            )
        )

    assert results
    assert all(result.metadata.authority == "CONGRESO_REPUBLICA" for result in results)
    assert any(result.metadata.source_url == "kb://local/ley-2220-2022" for result in results)