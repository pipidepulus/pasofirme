from uuid import uuid4

from fastapi.testclient import TestClient

from src.main import app
from src.api.routers.kb import get_kb_ingestion_service, get_kb_service
from src.schemas.kb import RegisterKbSourceResponse, SearchKbResult, SearchKbResultMetadata


class StubKbService:
    def search_kb(self, payload):
        return [
            SearchKbResult(
                source="https://www.icbf.gov.co/cargues/avance/index.html",
                chunk="Texto relevante",
                score=0.95,
                metadata=SearchKbResultMetadata(
                    source_url="https://www.icbf.gov.co/cargues/avance/index.html",
                    source_title="Ley 2220 de 2022",
                    document_type="ley_especial",
                    authority="CONGRESO_REPUBLICA",
                    jurisdiction="CO",
                ),
            )
        ]

    def reindex_source(self, source_id):
        return 2

    def cite_kb(self, payload):
        from src.schemas.kb import KbCitation

        return [
            KbCitation(
                quote="Texto relevante",
                source_title="Ley 2220 de 2022",
                source_url="https://www.icbf.gov.co/cargues/avance/index.html",
                document_type="ley_especial",
                authority="CONGRESO_REPUBLICA",
                jurisdiction="CO",
                score=0.95,
                required_for="demanda",
                stage="pre_demanda",
            )
        ]


class StubKbIngestionService:
    def register_source(self, payload):
        return RegisterKbSourceResponse(source_id=uuid4(), ingestion_status="pending")

    def build_ingest_task(self, source_id):
        from src.schemas.kb import KbIngestTask

        return KbIngestTask(
            source_id=source_id,
            authority="CONGRESO_REPUBLICA",
            source_url="https://www.icbf.gov.co/cargues/avance/index.html",
        )

    def build_refresh_task(self, payload):
        return payload

    def preview_refresh(self, payload):
        from src.schemas.kb import RefreshKbSourcesResponse

        return RefreshKbSourcesResponse(scheduled=1, processed=0, skipped=0, failed=0)

    def import_local_corpus(self, payload):
        from src.schemas.kb import ImportLocalKbCorpusResponse

        return ImportLocalKbCorpusResponse(scheduled=1, processed=1, skipped=0, failed=0)

    def list_local_corpus(self):
        from src.schemas.kb import LocalKbCorpusItem

        return [
            LocalKbCorpusItem(
                file_name="Ley_2220_de_2022.pdf",
                source_url="kb://local/ley-2220-2022",
                source_title="Ley 2220 de 2022",
                authority="CONGRESO_REPUBLICA",
                document_type="ley_especial",
                uso_expediente="soporte_procedimental",
                priority_level="alta",
                normative_weight="alta",
                jurisprudence_preference=None,
                precedent_level=None,
                validation_basis=["ley"],
            )
        ]


def test_search_kb_route_returns_results():
    app.dependency_overrides[get_kb_service] = lambda: StubKbService()
    client = TestClient(app)

    response = client.post("/search-kb", json={"query": "alimentos", "top_k": 1})

    assert response.status_code == 200
    assert response.json()[0]["metadata"]["authority"] == "CONGRESO_REPUBLICA"
    app.dependency_overrides.clear()


def test_search_kb_route_accepts_filters():
    app.dependency_overrides[get_kb_service] = lambda: StubKbService()
    client = TestClient(app)

    response = client.post(
        "/search-kb",
        json={
            "query": "alimentos",
            "top_k": 1,
            "document_type": "ley_especial",
            "stage": "pre_demanda",
            "required_for": "demanda",
            "authority": "CONGRESO_REPUBLICA",
        },
    )

    assert response.status_code == 200
    assert response.json()[0]["metadata"]["document_type"] == "ley_especial"
    app.dependency_overrides.clear()


def test_register_kb_source_route_creates_source():
    app.dependency_overrides[get_kb_ingestion_service] = lambda: StubKbIngestionService()
    client = TestClient(app)

    response = client.post(
        "/kb/sources",
        json={
            "source_url": "https://www.icbf.gov.co/cargues/avance/index.html",
            "source_title": "Ley 2220 de 2022",
            "authority": "CONGRESO_REPUBLICA",
            "document_type": "ley_especial",
            "metadata": {"jurisdiction": "CO", "validation_basis": ["ley"]},
        },
    )

    assert response.status_code == 201
    assert response.json()["ingestion_status"] == "pending"
    app.dependency_overrides.clear()


def test_cite_kb_route_returns_citations():
    app.dependency_overrides[get_kb_service] = lambda: StubKbService()
    client = TestClient(app)

    response = client.post(
        "/cite-kb",
        json={
            "query": "alimentos",
            "top_k": 1,
            "document_type": "ley_especial",
            "stage": "pre_demanda",
            "required_for": "demanda",
            "authority": "CONGRESO_REPUBLICA",
        },
    )

    assert response.status_code == 200
    assert response.json()[0]["source_url"] == "https://www.icbf.gov.co/cargues/avance/index.html"
    app.dependency_overrides.clear()


def test_import_local_kb_corpus_route_returns_summary():
    app.dependency_overrides[get_kb_ingestion_service] = lambda: StubKbIngestionService()
    client = TestClient(app)

    response = client.post(
        "/kb/import-local",
        json={
            "directory": "KB/",
            "files": ["Ley_2220_de_2022.pdf"],
            "reindex_existing": False,
            "authority_filter": "CONGRESO_REPUBLICA",
        },
    )

    assert response.status_code == 200
    assert response.json() == {"scheduled": 1, "processed": 1, "skipped": 0, "failed": 0}
    app.dependency_overrides.clear()


def test_list_local_kb_corpus_route_returns_manifest_items():
    app.dependency_overrides[get_kb_ingestion_service] = lambda: StubKbIngestionService()
    client = TestClient(app)

    response = client.get("/kb/local-corpus")

    assert response.status_code == 200
    payload = response.json()
    assert payload[0]["file_name"] == "Ley_2220_de_2022.pdf"
    assert payload[0]["authority"] == "CONGRESO_REPUBLICA"
    app.dependency_overrides.clear()