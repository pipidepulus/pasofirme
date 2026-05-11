from pathlib import Path
from uuid import uuid4

from src.core.config import Settings
from src.local_corpus_manifest import LocalKbCorpusEntry
from src.schemas.kb import ImportLocalKbCorpusRequest, IngestionStatus
from src.services.kb_ingestion_service import KbIngestionService


class FakeSourceRepository:
    def __init__(self) -> None:
        self.sources_by_id: dict[str, dict] = {}
        self.sources_by_url: dict[str, dict] = {}

    def upsert_source(self, payload):
        existing = self.sources_by_url.get(payload.source_url)
        source_id = existing["id"] if existing else uuid4()
        row = {
            "id": source_id,
            "authority": payload.authority.value,
            "source_domain": "local",
            "source_url": payload.source_url,
            "source_title": payload.source_title,
            "document_type": payload.document_type,
            "jurisdiction": payload.metadata.jurisdiction,
            "filing_authority": payload.metadata.filing_authority,
            "effective_date": None,
            "published_at": None,
            "last_crawled_at": None,
            "content_hash": existing["content_hash"] if existing else None,
            "raw_text": existing["raw_text"] if existing else None,
            "metadata": payload.metadata.model_dump(),
            "ingestion_status": IngestionStatus.PENDING.value,
            "active": True,
        }
        self.sources_by_id[str(source_id)] = row
        self.sources_by_url[payload.source_url] = row
        return {"source_id": source_id, "ingestion_status": IngestionStatus.PENDING.value}

    def get_source(self, source_id):
        return self.sources_by_id.get(str(source_id))

    def get_source_by_url(self, source_url):
        return self.sources_by_url.get(source_url)

    def mark_status(self, source_id, status):
        self.sources_by_id[str(source_id)]["ingestion_status"] = status.value

    def update_ingested_source(self, source_id, *, source_title, content_hash, raw_text, metadata):
        source = self.sources_by_id[str(source_id)]
        source["source_title"] = source_title
        source["content_hash"] = content_hash
        source["raw_text"] = raw_text
        source["metadata"] = {**source["metadata"], **metadata}
        source["ingestion_status"] = IngestionStatus.PROCESSED.value


class FakeKbService:
    def __init__(self) -> None:
        self.reindexed_ids: list[str] = []

    def reindex_source(self, source_id):
        self.reindexed_ids.append(str(source_id))
        return 2


class FakeContentExtractionService:
    def extract(self, content_type, content, source_url=None):
        return "Texto juridico local"

    def extract_title(self, html):
        return None


def test_import_local_corpus_loads_real_authority(tmp_path: Path):
    kb_dir = tmp_path / "KB"
    kb_dir.mkdir()
    (kb_dir / "Ley_2220_de_2022.pdf").write_bytes(b"fake pdf")

    settings = Settings(KB_LOCAL_SEED_DIRECTORY=str(kb_dir))
    source_repository = FakeSourceRepository()
    kb_service = FakeKbService()
    manifest = {
        "Ley_2220_de_2022.pdf": LocalKbCorpusEntry(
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
            validation_basis=("ley",),
        )
    }
    service = KbIngestionService(
        settings,
        source_repository,
        kb_service,
        FakeContentExtractionService(),
        local_corpus_index=manifest,
    )

    response = service.import_local_corpus(
        ImportLocalKbCorpusRequest(
            directory="KB/",
            files=["Ley_2220_de_2022.pdf"],
            reindex_existing=False,
        )
    )

    assert response.scheduled == 1
    assert response.processed == 1
    source = source_repository.get_source_by_url("kb://local/ley-2220-2022")
    assert source is not None
    assert source["authority"] == "CONGRESO_REPUBLICA"
    assert source["metadata"]["source_origin"] == "local_seed"
    assert source["metadata"]["validation_basis"] == ["ley"]
    assert source["metadata"]["jurisprudence_preference"] is None