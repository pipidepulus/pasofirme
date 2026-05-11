import os
from io import BytesIO
from pathlib import Path
from uuid import uuid4

import pytest
from docx import Document
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from src.api.routers.cases import get_evidence_analysis_service
from src.core.config import get_settings
from src.core.database import get_db_session
from src.core.database import _normalize_database_url
from src.main import app
from src.repositories.case_evidence_repository import CaseEvidenceRepository
from src.repositories.case_repository import CaseRepository
from src.schemas.cases import CaseCreateRequest, CaseGoal, ClaimantRole
from src.services.embedding_service import EmbeddingService


TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL") or os.getenv("DATABASE_URL") or get_settings().database_url
MIGRATION_PATHS = [
    Path("migrations/0002_cases_and_case_evidence.sql"),
    Path("migrations/0003_case_party_structure.sql"),
]


def _build_engine_or_skip():
    if not TEST_DATABASE_URL:
        pytest.skip("TEST_DATABASE_URL is required for Postgres integration tests")

    engine = create_engine(_normalize_database_url(TEST_DATABASE_URL), future=True)
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:  # pragma: no cover
        pytest.skip(f"Postgres test database is not reachable: {exc}")

    return engine


def _apply_cases_migration(engine, schema_name: str) -> None:
    raw_connection = engine.raw_connection()
    try:
        raw_connection.autocommit = True
        with raw_connection.cursor() as cursor:
            cursor.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')
            cursor.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema_name}"')
            cursor.execute(f'SET search_path TO "{schema_name}", public')
            for migration_path in MIGRATION_PATHS:
                cursor.execute(migration_path.read_text(encoding="utf-8"))
    finally:
        raw_connection.close()


def _drop_schema(engine, schema_name: str) -> None:
    with engine.begin() as connection:
        connection.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{schema_name}" CASCADE')


def _set_search_path(session: Session, schema_name: str) -> None:
    session.execute(text(f'SET search_path TO "{schema_name}", public'))


def _vector_literal(values: list[float]) -> str:
    return "[" + ",".join(f"{value:.8f}" for value in values) + "]"


def _seed_kb_citation_sources(engine, schema_name: str) -> None:
    settings = get_settings().model_copy(update={"openai_api_key": None})
    embedding_service = EmbeddingService(settings)
    sources = [
        {
            "source_url": "kb://integration/codigo-infancia-alimentos",
            "source_title": "Código de Infancia y Adolescencia",
            "document_type": "codigo_especial",
            "authority": "CONGRESO_REPUBLICA",
            "raw_text": (
                "El incumplimiento de la obligación alimentaria faculta a la persona cuidadora para acudir "
                "al juez de familia y solicitar la fijación de cuota alimentaria en favor del menor cuando el "
                "obligado deja de aportar a salud, educación y alimentación."
            ),
            "source_metadata": '{"priority_level":"alta","normative_weight":"alta","validation_basis":["ley"],"uso_expediente":"fundamento_principal"}',
            "chunk_metadata": '{"stage":"demanda","required_for":"demanda"}',
        },
        {
            "source_url": "kb://integration/constitucion-proteccion-menor",
            "source_title": "Constitución Política de Colombia",
            "document_type": "constitucion",
            "authority": "ESTADO_COLOMBIANO",
            "raw_text": (
                "Los derechos de los niños prevalecen sobre los derechos de los demás y la familia, la sociedad y el Estado "
                "deben garantizar su alimentación, salud, educación y desarrollo integral cuando exista incumplimiento del obligado."
            ),
            "source_metadata": '{"priority_level":"alta","normative_weight":"maxima","validation_basis":["constitucion"],"uso_expediente":"fundamento_principal"}',
            "chunk_metadata": '{"stage":"demanda","required_for":"demanda"}',
        },
        {
            "source_url": "kb://integration/codigo-civil-alimentos",
            "source_title": "Código Civil Colombiano",
            "document_type": "codigo_sustantivo",
            "authority": "CONGRESO_REPUBLICA",
            "raw_text": (
                "La cuota alimentaria comprende lo necesario para la subsistencia, habitación, salud y educación del menor, "
                "y puede reclamarse judicialmente cuando el padre o madre obligado incumple su deber de alimentos."
            ),
            "source_metadata": '{"priority_level":"media","normative_weight":"media_baja","validation_basis":["codigo"],"uso_expediente":"fundamento_principal"}',
            "chunk_metadata": '{"stage":"demanda","required_for":"demanda"}',
        },
    ]

    _seed_kb_sources(engine, schema_name, embedding_service, sources)


def _seed_kb_jurisprudential_sources(engine, schema_name: str) -> None:
    settings = get_settings().model_copy(update={"openai_api_key": None})
    embedding_service = EmbeddingService(settings)
    sources = [
        {
            "source_url": "kb://integration/sentencia-t-123-2024",
            "source_title": "Sentencia T-123 de 2024",
            "document_type": "sentencia",
            "authority": "CORTE_CONSTITUCIONAL",
            "raw_text": (
                "La Corte Constitucional reiteró que los derechos del menor a alimentos, salud y educación exigen protección judicial "
                "inmediata cuando el progenitor incumple de forma persistente la cuota y desconoce el interés superior del niño."
            ),
            "source_metadata": '{"priority_level":"alta","normative_weight":"maxima","validation_basis":["jurisprudencia","precedente"],"uso_expediente":"fundamento_principal","jurisprudence_preference":"preferente","precedent_level":"alta_corte"}',
            "chunk_metadata": '{"stage":"demanda","required_for":"demanda"}',
        },
        {
            "source_url": "kb://integration/sentencia-su-210-2023",
            "source_title": "Sentencia SU-210 de 2023",
            "document_type": "jurisprudencia",
            "authority": "CORTE_CONSTITUCIONAL",
            "raw_text": (
                "La jurisprudencia unificada precisó que la autoridad judicial debe adoptar medidas eficaces para asegurar la cuota alimentaria "
                "cuando existe incumplimiento reiterado del obligado y afectación material del menor."
            ),
            "source_metadata": '{"priority_level":"alta","normative_weight":"alta","validation_basis":["jurisprudencia","sentencia"],"uso_expediente":"fundamento_principal","jurisprudence_preference":"preferente","precedent_level":"alta_corte"}',
            "chunk_metadata": '{"stage":"demanda","required_for":"demanda"}',
        },
        {
            "source_url": "kb://integration/constitucion-proteccion-menor",
            "source_title": "Constitución Política de Colombia",
            "document_type": "constitucion",
            "authority": "ESTADO_COLOMBIANO",
            "raw_text": (
                "Los derechos de los niños prevalecen sobre los derechos de los demás y el Estado debe asegurar su alimentación y desarrollo integral."
            ),
            "source_metadata": '{"priority_level":"alta","normative_weight":"maxima","validation_basis":["constitucion"],"uso_expediente":"fundamento_principal"}',
            "chunk_metadata": '{"stage":"demanda","required_for":"demanda"}',
        },
    ]

    _seed_kb_sources(engine, schema_name, embedding_service, sources)


def _seed_kb_sources(engine, schema_name: str, embedding_service: EmbeddingService, sources: list[dict]) -> None:

    with Session(engine) as session:
        _set_search_path(session, schema_name)
        session.execute(text('CREATE EXTENSION IF NOT EXISTS "vector"'))
        session.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS kb_sources (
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
                  ingestion_status TEXT NOT NULL DEFAULT 'processed',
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
                CREATE TABLE IF NOT EXISTS kb_chunks (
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
        for source in sources:
            embedding_literal = _vector_literal(embedding_service.embed_query(source["raw_text"]))
            source_id = session.execute(
                text(
                    """
                    INSERT INTO kb_sources (
                      authority,
                      source_domain,
                      source_url,
                      source_title,
                      document_type,
                      jurisdiction,
                      raw_text,
                      metadata,
                      ingestion_status,
                      active
                    ) VALUES (
                      :authority,
                      'pasofirme.test',
                      :source_url,
                      :source_title,
                      :document_type,
                      'CO',
                      :raw_text,
                      CAST(:metadata AS jsonb),
                      'processed',
                      TRUE
                    )
                    RETURNING id
                    """
                ),
                {
                    "authority": source["authority"],
                    "source_url": source["source_url"],
                    "source_title": source["source_title"],
                    "document_type": source["document_type"],
                    "raw_text": source["raw_text"],
                    "metadata": source["source_metadata"],
                },
            ).scalar_one()
            session.execute(
                text(
                    """
                    INSERT INTO kb_chunks (
                      source_id,
                      chunk_index,
                      chunk,
                      embedding,
                      metadata
                    ) VALUES (
                      :source_id,
                      0,
                      :chunk,
                      CAST(:embedding AS vector),
                      CAST(:metadata AS jsonb)
                    )
                    """
                ),
                {
                    "source_id": str(source_id),
                    "chunk": source["raw_text"],
                    "embedding": embedding_literal,
                    "metadata": source["chunk_metadata"],
                },
            )
        session.commit()


class StubEvidenceAnalysisService:
    async def analyze_upload(self, payload, upload):
        file_name = payload.file_name or "evidence.bin"
        mime_type = payload.mime_type or "application/octet-stream"
        upload_bytes = await upload.read() if upload is not None else None

        if payload.evidence_type.value == "audio_case_narration":
            return {
                "binary_content": b"audio-original",
                "normalized_file_name": "relato.mp3",
                "normalized_mime_type": "audio/mpeg",
                "normalized_binary_content": b"audio-normalized",
                "extracted_text": "texto extraido desde evidencia",
                "transcription_text": "El padre reconoce que no ha pagado.",
                "classification_label": "audio_relato_caso",
                "classification_confidence": "alta",
                "classification_rationale": "Audio de relato identificado por integracion.",
                "annex_title": "audio relato caso - relato.ogg",
                "structured_chat": None,
                "moderation": {
                    "moderation_scope": "evidence",
                    "should_block": False,
                    "evidentiary_language_allowed": True,
                    "contains_profanity": False,
                    "contains_threats": False,
                    "rationale": "Evidencia valida para el expediente.",
                },
                "derived_case_data": {},
            }

        annex_by_type = {
            "civil_registry": "registro civil del menor",
            "identity_document": "documento identidad solicitante",
        }
        derived_case_data = {}
        if payload.evidence_type.value == "civil_registry":
            derived_case_data = {
                "child_data": {
                    "full_name": "Juan David Rodriguez",
                    "document_type": "registro_civil",
                    "document_number": "NUIP123456",
                }
            }
        if payload.evidence_type.value == "identity_document":
            derived_case_data = {
                "caregiver_data": {
                    "full_name": "Maria Rodriguez",
                    "document_type": "cedula_ciudadania",
                    "document_number": "1234567890",
                }
            }
        return {
            "binary_content": upload_bytes,
            "normalized_file_name": None,
            "normalized_mime_type": None,
            "normalized_binary_content": None,
            "extracted_text": f"Texto util de {annex_by_type.get(payload.evidence_type.value, file_name)}",
            "transcription_text": None,
            "classification_label": payload.evidence_type.value,
            "classification_confidence": "alta",
            "classification_rationale": "Documento identificado por integracion.",
            "annex_title": f"{annex_by_type.get(payload.evidence_type.value, 'documento')} - {file_name}",
            "structured_chat": None,
            "moderation": {
                "moderation_scope": "evidence",
                "should_block": False,
                "evidentiary_language_allowed": True,
                "contains_profanity": False,
                "contains_threats": False,
                "rationale": "Evidencia valida para el expediente.",
            },
            "derived_case_data": derived_case_data,
        }


@pytest.fixture
def postgres_cases_env():
    engine = _build_engine_or_skip()
    schema_name = f"pf_cases_http_{uuid4().hex}"
    _apply_cases_migration(engine, schema_name)
    try:
        yield engine, schema_name
    finally:
        app.dependency_overrides.clear()
        _drop_schema(engine, schema_name)


def _override_db_session(engine, schema_name: str):
    def _session_override():
        with Session(engine) as session:
            _set_search_path(session, schema_name)
            yield session

    return _session_override


def _create_case_via_api(client: TestClient, narrative_text: str) -> str:
    response = client.post(
        "/cases",
        json={
            "claimant_role": "madre_cuidadora",
            "narrative_text": narrative_text,
            "goal": "judicial_demand",
        },
    )
    assert response.status_code == 201
    return response.json()["case_id"]


def _upload_audio_evidence_via_api(client: TestClient, case_id: str):
    response = client.post(
        f"/cases/{case_id}/evidence",
        data={"evidence_type": "audio_case_narration", "description": "Audio principal"},
        files={"file": ("relato.ogg", b"audio-bytes", "audio/ogg")},
    )
    assert response.status_code == 200
    return response.json()


def _upload_document_evidence_via_api(
    client: TestClient,
    case_id: str,
    *,
    evidence_type: str,
    file_name: str,
    mime_type: str,
    description: str,
    content: bytes,
):
    response = client.post(
        f"/cases/{case_id}/evidence",
        data={"evidence_type": evidence_type, "description": description},
        files={"file": (file_name, content, mime_type)},
    )
    assert response.status_code == 200
    return response.json()


def _declare_respondent_via_api(client: TestClient, case_id: str) -> None:
    response = client.post(
        f"/cases/{case_id}/intake",
        json={
            "respondent_data": {
                "full_name": "Carlos Perez",
                "document_type": "otro",
                "document_number": "",
                "relationship_to_child": "padre",
                "contact_phone": "",
                "contact_email": "",
                "address": "Cucuta",
                "notes": "Conductor independiente",
            },
            "respondent_summary": "Carlos Perez, padre del menor",
            "claim_summary": "Que se fije cuota alimentaria a favor del menor.",
        },
    )
    assert response.status_code == 200


@pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL is required for Postgres integration tests")
def test_cases_migration_supports_case_and_evidence_persistence() -> None:
    engine = _build_engine_or_skip()
    schema_name = f"pf_cases_{uuid4().hex}"
    _apply_cases_migration(engine, schema_name)

    try:
        with Session(engine) as session:
            _set_search_path(session, schema_name)

            tables = {
                row[0]
                for row in session.execute(
                    text(
                        """
                        SELECT table_name
                        FROM information_schema.tables
                        WHERE table_schema = :schema_name
                        """
                    ),
                    {"schema_name": schema_name},
                )
            }
            assert {"cases", "case_evidence"}.issubset(tables)

            case_repository = CaseRepository(session)
            evidence_repository = CaseEvidenceRepository(session)

            created_case = case_repository.create_case(
                CaseCreateRequest(
                    claimant_role=ClaimantRole.MADRE_CUIDADORA,
                    narrative_text="El padre dejó de aportar hace ocho meses.",
                    goal=CaseGoal.JUDICIAL_DEMAND,
                )
            )

            case_id = created_case["id"]
            assert created_case["control_number"] == 1
            persisted_case = case_repository.get_case(case_id)
            assert persisted_case is not None
            assert persisted_case["narrative_text"] == "El padre dejó de aportar hace ocho meses."
            assert int(persisted_case["evidence_count"]) == 0

            created_evidence = evidence_repository.create_evidence(
                case_id=case_id,
                evidence_type="audio_case_narration",
                file_name="relato.ogg",
                mime_type="audio/ogg",
                description="Relato inicial",
                binary_content=b"ogg-audio",
                normalized_file_name="relato.mp3",
                normalized_mime_type="audio/mpeg",
                normalized_binary_content=b"mp3-audio",
                extracted_text=None,
                transcription_text="El padre reconoce que no ha pagado.",
                metadata={"source": "integration-test"},
            )

            assert created_evidence["case_id"] == case_id
            assert created_evidence["normalized_file_name"] == "relato.mp3"

            listed_evidence = evidence_repository.list_case_evidence(case_id)
            assert len(listed_evidence) == 1
            assert listed_evidence[0]["transcription_text"] == "El padre reconoce que no ha pagado."

            refreshed_case = case_repository.get_case(case_id)
            assert refreshed_case is not None
            assert int(refreshed_case["evidence_count"]) == 1

            session.execute(text("DELETE FROM cases WHERE id = :case_id"), {"case_id": str(case_id)})
            session.commit()

            remaining_evidence = session.execute(text("SELECT COUNT(*) FROM case_evidence")).scalar_one()
            assert remaining_evidence == 0
    finally:
        _drop_schema(engine, schema_name)


@pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL is required for Postgres integration tests")
def test_get_cases_route_reads_persisted_rows_from_postgres(postgres_cases_env) -> None:
    engine, schema_name = postgres_cases_env
    app.dependency_overrides[get_db_session] = _override_db_session(engine, schema_name)
    client = TestClient(app)

    create_response = client.post(
        "/cases",
        json={
            "claimant_role": "madre_cuidadora",
            "narrative_text": "El padre dejó de aportar hace ocho meses y no responde mensajes.",
            "goal": "judicial_demand",
        },
    )

    assert create_response.status_code == 201
    control_number = create_response.json()["control_number"]

    list_response = client.get(f"/cases?q={control_number}")

    assert list_response.status_code == 200
    payload = list_response.json()
    assert payload["total"] == 1
    assert payload["items"][0]["control_number"] == control_number
    assert payload["items"][0]["claimant_role"] == "madre_cuidadora"
    assert payload["items"][0]["evidence_count"] == 0


@pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL is required for Postgres integration tests")
def test_post_case_evidence_route_persists_row_in_postgres(postgres_cases_env) -> None:
    engine, schema_name = postgres_cases_env
    app.dependency_overrides[get_db_session] = _override_db_session(engine, schema_name)
    app.dependency_overrides[get_evidence_analysis_service] = lambda: StubEvidenceAnalysisService()
    client = TestClient(app)

    case_id = _create_case_via_api(client, "Necesito adjuntar el audio donde reconoce la deuda.")
    evidence_payload = _upload_audio_evidence_via_api(client, case_id)

    assert evidence_payload["normalized_file_name"] == "relato.mp3"
    assert evidence_payload["transcription_text"] == "El padre reconoce que no ha pagado."
    assert evidence_payload["has_normalized_audio"] is True

    with Session(engine) as session:
        _set_search_path(session, schema_name)
        evidence_count = session.execute(text("SELECT COUNT(*) FROM case_evidence WHERE case_id = :case_id"), {"case_id": case_id}).scalar_one()
        persisted_case = session.execute(
            text("SELECT COUNT(*) FROM cases WHERE id = :case_id"),
            {"case_id": case_id},
        ).scalar_one()
        persisted_transcription = session.execute(
            text("SELECT transcription_text FROM case_evidence WHERE case_id = :case_id LIMIT 1"),
            {"case_id": case_id},
        ).scalar_one()

    assert persisted_case == 1
    assert evidence_count == 1
    assert persisted_transcription == "El padre reconoce que no ha pagado."


@pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL is required for Postgres integration tests")
def test_get_case_evidence_route_lists_persisted_annexes(postgres_cases_env) -> None:
    engine, schema_name = postgres_cases_env
    app.dependency_overrides[get_db_session] = _override_db_session(engine, schema_name)
    app.dependency_overrides[get_evidence_analysis_service] = lambda: StubEvidenceAnalysisService()
    client = TestClient(app)

    case_id = _create_case_via_api(client, "Voy a adjuntar el audio del incumplimiento.")
    uploaded_evidence = _upload_audio_evidence_via_api(client, case_id)

    list_response = client.get(f"/cases/{case_id}/evidence")

    assert list_response.status_code == 200
    payload = list_response.json()
    assert len(payload) == 1
    assert payload[0]["evidence_id"] == uploaded_evidence["evidence_id"]
    assert payload[0]["normalized_download_path"].endswith("variant=normalized")
    assert payload[0]["original_download_path"].endswith("variant=original")
    assert payload[0]["transcription_text"] == "El padre reconoce que no ha pagado."


@pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL is required for Postgres integration tests")
def test_download_case_evidence_route_serves_original_and_normalized_annexes(postgres_cases_env) -> None:
    engine, schema_name = postgres_cases_env
    app.dependency_overrides[get_db_session] = _override_db_session(engine, schema_name)
    app.dependency_overrides[get_evidence_analysis_service] = lambda: StubEvidenceAnalysisService()
    client = TestClient(app)

    case_id = _create_case_via_api(client, "Necesito descargar el anexo original y el normalizado.")
    uploaded_evidence = _upload_audio_evidence_via_api(client, case_id)
    evidence_id = uploaded_evidence["evidence_id"]

    original_response = client.get(f"/cases/{case_id}/evidence/{evidence_id}/download?variant=original")
    normalized_response = client.get(f"/cases/{case_id}/evidence/{evidence_id}/download?variant=normalized")

    assert original_response.status_code == 200
    assert original_response.content == b"audio-original"
    assert original_response.headers["content-type"].startswith("audio/ogg")
    assert 'filename="relato.ogg"' in original_response.headers["content-disposition"]

    assert normalized_response.status_code == 200
    assert normalized_response.content == b"audio-normalized"
    assert normalized_response.headers["content-type"].startswith("audio/mpeg")
    assert 'filename="relato.mp3"' in normalized_response.headers["content-disposition"]


@pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL is required for Postgres integration tests")
def test_checklist_evaluate_route_updates_case_status_from_real_postgres_data(postgres_cases_env) -> None:
    engine, schema_name = postgres_cases_env
    app.dependency_overrides[get_db_session] = _override_db_session(engine, schema_name)
    app.dependency_overrides[get_evidence_analysis_service] = lambda: StubEvidenceAnalysisService()
    client = TestClient(app)

    case_id = _create_case_via_api(client, "Tengo relato del caso y un audio donde se reconoce la deuda.")
    _upload_audio_evidence_via_api(client, case_id)

    checklist_response = client.post(f"/cases/{case_id}/checklist/evaluate")

    assert checklist_response.status_code == 200
    payload = checklist_response.json()
    assert payload["ready_for_draft"] is False
    assert "registro civil del menor" in payload["missing_critical"]
    assert "documento de identidad de quien solicita" in payload["missing_critical"]
    assert payload["next_step"] == "upload_missing_evidence"
    assert payload["warnings"] == []

    with Session(engine) as session:
        _set_search_path(session, schema_name)
        persisted_status = session.execute(
            text("SELECT status FROM cases WHERE id = :case_id"),
            {"case_id": case_id},
        ).scalar_one()

    assert persisted_status == "needs_evidence"


@pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL is required for Postgres integration tests")
def test_checklist_evaluate_route_reaches_ready_for_review_with_required_evidence(postgres_cases_env) -> None:
    engine, schema_name = postgres_cases_env
    app.dependency_overrides[get_db_session] = _override_db_session(engine, schema_name)
    app.dependency_overrides[get_evidence_analysis_service] = lambda: StubEvidenceAnalysisService()
    client = TestClient(app)

    case_id = _create_case_via_api(client, "Tengo relato del caso, audio, registro civil e identificacion de la solicitante.")
    _upload_audio_evidence_via_api(client, case_id)
    _upload_document_evidence_via_api(
        client,
        case_id,
        evidence_type="civil_registry",
        file_name="registro-civil.pdf",
        mime_type="application/pdf",
        description="Registro civil del menor",
        content=b"pdf-civil-registry",
    )
    _upload_document_evidence_via_api(
        client,
        case_id,
        evidence_type="identity_document",
        file_name="cedula.pdf",
        mime_type="application/pdf",
        description="Documento de identidad de la solicitante",
        content=b"pdf-identity-document",
    )
    _declare_respondent_via_api(client, case_id)

    checklist_response = client.post(f"/cases/{case_id}/checklist/evaluate")

    assert checklist_response.status_code == 200
    payload = checklist_response.json()
    assert payload["ready_for_draft"] is True
    assert payload["missing_critical"] == []
    assert payload["next_step"] == "generate_draft"

    with Session(engine) as session:
        _set_search_path(session, schema_name)
        persisted_status = session.execute(
            text("SELECT status FROM cases WHERE id = :case_id"),
            {"case_id": case_id},
        ).scalar_one()

    assert persisted_status == "ready_for_review"


@pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL is required for Postgres integration tests")
def test_dossier_generate_route_returns_structured_report_from_real_http_flow(postgres_cases_env) -> None:
    engine, schema_name = postgres_cases_env
    app.dependency_overrides[get_db_session] = _override_db_session(engine, schema_name)
    app.dependency_overrides[get_evidence_analysis_service] = lambda: StubEvidenceAnalysisService()
    client = TestClient(app)

    case_id = _create_case_via_api(client, "Quiero generar el expediente con el soporte base del caso.")
    _upload_audio_evidence_via_api(client, case_id)
    _upload_document_evidence_via_api(
        client,
        case_id,
        evidence_type="civil_registry",
        file_name="registro-civil.pdf",
        mime_type="application/pdf",
        description="Registro civil del menor",
        content=b"pdf-civil-registry",
    )
    _upload_document_evidence_via_api(
        client,
        case_id,
        evidence_type="identity_document",
        file_name="cedula.pdf",
        mime_type="application/pdf",
        description="Documento de identidad de la solicitante",
        content=b"pdf-identity-document",
    )
    _declare_respondent_via_api(client, case_id)

    response = client.post(f"/cases/{case_id}/dossier/generate")

    assert response.status_code == 200
    payload = response.json()
    titles = [section["title"] for section in payload["sections"]]
    assert payload["status"] == "ready_for_review"
    assert payload["evidence_count"] == 3
    assert payload["annex_count"] == 3
    assert payload["file_name"].startswith("expediente_PF-")
    assert payload["download_path"] == f"/cases/{case_id}/dossier/download"
    assert "I. HECHOS" in titles
    assert "II. PRETENSIONES" in titles
    assert "VI. NOTIFICACIONES" in titles


@pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL is required for Postgres integration tests")
def test_dossier_download_route_returns_docx_from_real_http_flow(postgres_cases_env) -> None:
    engine, schema_name = postgres_cases_env
    app.dependency_overrides[get_db_session] = _override_db_session(engine, schema_name)
    app.dependency_overrides[get_evidence_analysis_service] = lambda: StubEvidenceAnalysisService()
    client = TestClient(app)

    case_id = _create_case_via_api(client, "Necesito descargar el expediente generado para revision.")
    _upload_audio_evidence_via_api(client, case_id)
    _upload_document_evidence_via_api(
        client,
        case_id,
        evidence_type="civil_registry",
        file_name="registro-civil.pdf",
        mime_type="application/pdf",
        description="Registro civil del menor",
        content=b"pdf-civil-registry",
    )
    _upload_document_evidence_via_api(
        client,
        case_id,
        evidence_type="identity_document",
        file_name="cedula.pdf",
        mime_type="application/pdf",
        description="Documento de identidad de la solicitante",
        content=b"pdf-identity-document",
    )
    _declare_respondent_via_api(client, case_id)

    response = client.get(f"/cases/{case_id}/dossier/download")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith(
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    assert 'filename="expediente_' in response.headers["content-disposition"]

    document = Document(BytesIO(response.content))
    text = "\n".join(paragraph.text for paragraph in document.paragraphs)
    assert "SEÑOR" in text
    assert "REF: DEMANDA JUDICIAL DE ALIMENTOS" in text
    assert "III. PRUEBAS" in text


@pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL is required for Postgres integration tests")
def test_dossier_generate_route_returns_non_empty_kb_citations_with_seeded_schema(postgres_cases_env) -> None:
    engine, schema_name = postgres_cases_env
    _seed_kb_citation_sources(engine, schema_name)
    app.dependency_overrides[get_db_session] = _override_db_session(engine, schema_name)
    app.dependency_overrides[get_evidence_analysis_service] = lambda: StubEvidenceAnalysisService()
    client = TestClient(app)

    case_id = _create_case_via_api(
        client,
        "El padre dejó de aportar a salud, educación y alimentación; necesito fundamento jurídico para la demanda.",
    )
    _upload_audio_evidence_via_api(client, case_id)
    _upload_document_evidence_via_api(
        client,
        case_id,
        evidence_type="civil_registry",
        file_name="registro-civil.pdf",
        mime_type="application/pdf",
        description="Registro civil del menor",
        content=b"pdf-civil-registry",
    )
    _upload_document_evidence_via_api(
        client,
        case_id,
        evidence_type="identity_document",
        file_name="cedula.pdf",
        mime_type="application/pdf",
        description="Documento de identidad de la solicitante",
        content=b"pdf-identity-document",
    )
    _declare_respondent_via_api(client, case_id)

    response = client.post(f"/cases/{case_id}/dossier/generate")

    assert response.status_code == 200
    payload = response.json()
    assert payload["citations_count"] >= 3
    assert any(section["title"] == "IV. FUNDAMENTOS DE DERECHO" for section in payload["sections"])
    legal_section = next(section for section in payload["sections"] if section["title"] == "IV. FUNDAMENTOS DE DERECHO")
    legal_lines = [line.strip() for line in legal_section["content"].splitlines() if line.strip()]
    assert len(legal_lines) >= 3
    assert legal_lines[0].startswith("1. Constitución Política de Colombia")
    assert legal_lines[1].startswith("2. Código de Infancia y Adolescencia")
    assert legal_lines[2].startswith("3. Código Civil Colombiano")
    assert legal_section["content"].index("Constitución Política de Colombia") < legal_section["content"].index("Código de Infancia y Adolescencia")
    assert legal_section["content"].index("Código de Infancia y Adolescencia") < legal_section["content"].index("Código Civil Colombiano")

    download_response = client.get(f"/cases/{case_id}/dossier/download")

    assert download_response.status_code == 200
    document = Document(BytesIO(download_response.content))
    document_text = "\n".join(paragraph.text for paragraph in document.paragraphs)
    assert "Constitución Política de Colombia" in document_text
    assert "Código de Infancia y Adolescencia" in document_text
    assert "Código Civil Colombiano" in document_text
    assert document_text.index("Constitución Política de Colombia") < document_text.index("Código de Infancia y Adolescencia")
    assert document_text.index("Código de Infancia y Adolescencia") < document_text.index("Código Civil Colombiano")


@pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL is required for Postgres integration tests")
def test_dossier_generate_route_prioritizes_jurisprudence_when_precedents_are_seeded(postgres_cases_env) -> None:
    engine, schema_name = postgres_cases_env
    _seed_kb_jurisprudential_sources(engine, schema_name)
    app.dependency_overrides[get_db_session] = _override_db_session(engine, schema_name)
    app.dependency_overrides[get_evidence_analysis_service] = lambda: StubEvidenceAnalysisService()
    client = TestClient(app)

    case_id = _create_case_via_api(
        client,
        "El incumplimiento persistente de la cuota alimentaria afecta de forma inmediata salud y educación del menor; necesito un precedente fuerte de alta corte para fundamentar la demanda.",
    )
    _upload_audio_evidence_via_api(client, case_id)
    _upload_document_evidence_via_api(
        client,
        case_id,
        evidence_type="civil_registry",
        file_name="registro-civil.pdf",
        mime_type="application/pdf",
        description="Registro civil del menor",
        content=b"pdf-civil-registry",
    )
    _upload_document_evidence_via_api(
        client,
        case_id,
        evidence_type="identity_document",
        file_name="cedula.pdf",
        mime_type="application/pdf",
        description="Documento de identidad de la solicitante",
        content=b"pdf-identity-document",
    )
    _declare_respondent_via_api(client, case_id)

    response = client.post(f"/cases/{case_id}/dossier/generate")

    assert response.status_code == 200
    payload = response.json()
    assert payload["citations_count"] >= 3
    legal_section = next(section for section in payload["sections"] if section["title"] == "IV. FUNDAMENTOS DE DERECHO")
    legal_lines = [line.strip() for line in legal_section["content"].splitlines() if line.strip()]

    top_two_legal_lines = legal_lines[:2]
    assert any(line.startswith("1. Sentencia ") for line in top_two_legal_lines)
    assert all("Sentencia" in line for line in top_two_legal_lines)
    assert any("Sentencia T-123 de 2024" in line for line in top_two_legal_lines)
    assert any("Sentencia SU-210 de 2023" in line for line in top_two_legal_lines)
    assert legal_lines[2].startswith("3. Constitución Política de Colombia")
    assert legal_section["content"].index("Sentencia T-123 de 2024") < legal_section["content"].index("Constitución Política de Colombia")
    assert legal_section["content"].index("Sentencia SU-210 de 2023") < legal_section["content"].index("Constitución Política de Colombia")

    download_response = client.get(f"/cases/{case_id}/dossier/download")

    assert download_response.status_code == 200
    document = Document(BytesIO(download_response.content))
    document_text = "\n".join(paragraph.text for paragraph in document.paragraphs)
    assert "Sentencia T-123 de 2024" in document_text
    assert "Sentencia SU-210 de 2023" in document_text
    assert "Constitución Política de Colombia" in document_text
    assert document_text.index("Sentencia T-123 de 2024") < document_text.index("Constitución Política de Colombia")
    assert document_text.index("Sentencia SU-210 de 2023") < document_text.index("Constitución Política de Colombia")


@pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL is required for Postgres integration tests")
def test_get_case_detail_route_reflects_ready_for_review_and_evidence_count_after_checklist_and_dossier(postgres_cases_env) -> None:
    engine, schema_name = postgres_cases_env
    _seed_kb_citation_sources(engine, schema_name)
    app.dependency_overrides[get_db_session] = _override_db_session(engine, schema_name)
    app.dependency_overrides[get_evidence_analysis_service] = lambda: StubEvidenceAnalysisService()
    client = TestClient(app)

    case_id = _create_case_via_api(client, "Relato listo para revisión con soporte documental y narrativo.")
    _upload_audio_evidence_via_api(client, case_id)
    _upload_document_evidence_via_api(
        client,
        case_id,
        evidence_type="civil_registry",
        file_name="registro-civil.pdf",
        mime_type="application/pdf",
        description="Registro civil del menor",
        content=b"pdf-civil-registry",
    )
    _upload_document_evidence_via_api(
        client,
        case_id,
        evidence_type="identity_document",
        file_name="cedula.pdf",
        mime_type="application/pdf",
        description="Documento de identidad de la solicitante",
        content=b"pdf-identity-document",
    )
    _declare_respondent_via_api(client, case_id)

    checklist_response = client.post(f"/cases/{case_id}/checklist/evaluate")
    dossier_response = client.post(f"/cases/{case_id}/dossier/generate")
    detail_response = client.get(f"/cases/{case_id}")

    assert checklist_response.status_code == 200
    assert dossier_response.status_code == 200
    assert detail_response.status_code == 200

    payload = detail_response.json()
    assert payload["status"] == "ready_for_review"
    assert payload["evidence_count"] == 3
    assert payload["control_number"].startswith("PF-")
    assert payload["narrative_text"] == "Relato listo para revisión con soporte documental y narrativo."