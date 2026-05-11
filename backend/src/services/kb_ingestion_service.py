import hashlib
from pathlib import Path
from urllib.parse import urlparse
from uuid import UUID

import httpx

from src.core.config import Settings
from src.local_corpus_manifest import LOCAL_KB_CORPUS_INDEX, LocalKbCorpusEntry
from src.repositories.kb_source_repository import KbSourceRepository
from src.schemas.kb import (
    ImportLocalKbCorpusRequest,
    ImportLocalKbCorpusResponse,
    IngestionStatus,
    KbIngestTask,
    KbRefreshTask,
    LocalKbCorpusItem,
    RefreshKbSourcesResponse,
    RegisterKbSourceRequest,
    RegisterKbSourceResponse,
)
from src.services.content_extraction_service import ContentExtractionService
from src.services.kb_service import KbService


class KbIngestionService:
    def __init__(
        self,
        settings: Settings,
        source_repository: KbSourceRepository,
        kb_service: KbService,
        content_extraction_service: ContentExtractionService | None = None,
        local_corpus_index: dict[str, LocalKbCorpusEntry] | None = None,
    ) -> None:
        self.settings = settings
        self.source_repository = source_repository
        self.kb_service = kb_service
        self.content_extraction_service = content_extraction_service or ContentExtractionService()
        self.local_corpus_index = local_corpus_index or LOCAL_KB_CORPUS_INDEX

    def register_source(self, payload: RegisterKbSourceRequest) -> RegisterKbSourceResponse:
        if payload.metadata.source_origin != "local_seed":
            self._validate_remote_source_url(payload.source_url)
        row = self.source_repository.upsert_source(payload)
        return RegisterKbSourceResponse.model_validate(row)

    def build_ingest_task(self, source_id: UUID) -> KbIngestTask:
        source = self.source_repository.get_source(source_id)
        if source is None:
            raise ValueError("KB source not found")
        metadata = dict(source["metadata"] or {})
        if metadata.get("source_origin") != "local_seed":
            self._validate_remote_source_url(source["source_url"])
        self.source_repository.mark_status(source_id, IngestionStatus.PROCESSING)
        return KbIngestTask(
            source_id=source_id,
            authority=source["authority"],
            source_url=source["source_url"],
        )

    def preview_refresh(self, payload: KbRefreshTask) -> RefreshKbSourcesResponse:
        candidates = self.source_repository.list_sources_for_refresh(
            payload.authority.value,
            payload.limit,
            payload.active_only,
        )
        scheduled = len(candidates)
        skipped = max(0, payload.limit - scheduled)
        return RefreshKbSourcesResponse(scheduled=scheduled, processed=0, skipped=skipped, failed=0)

    def ingest_source(self, payload: KbIngestTask) -> int:
        source = self.source_repository.get_source(payload.source_id)
        if source is None:
            raise ValueError("KB source not found")

        source_metadata = dict(source["metadata"] or {})
        source_origin = source_metadata.get("source_origin")
        if source_origin == "local_seed":
            content_type, normalized_text = self._extract_local_source(
                source_path=source_metadata.get("source_path"),
                source_url=payload.source_url,
            )
            extracted_title = source["source_title"]
        else:
            response = httpx.get(str(payload.source_url), timeout=30.0, follow_redirects=True)
            response.raise_for_status()
            content_type = response.headers.get("content-type", "")
            body = response.content if "application/pdf" in content_type else response.text
            normalized_text = self.content_extraction_service.extract(content_type, body, source_url=str(payload.source_url))
            extracted_title = self._extract_title(response.text) or source["source_title"]

        content_hash = hashlib.md5(normalized_text.encode("utf-8")).hexdigest()

        if source["content_hash"] == content_hash:
            self.source_repository.mark_status(payload.source_id, IngestionStatus.SKIPPED)
            return 0

        metadata = dict(source_metadata)
        metadata["source_domain"] = urlparse(str(payload.source_url)).netloc or "local"
        metadata["content_type"] = content_type
        self.source_repository.update_ingested_source(
            payload.source_id,
            source_title=extracted_title,
            content_hash=content_hash,
            raw_text=normalized_text,
            metadata=metadata,
        )
        return self.kb_service.reindex_source(payload.source_id)

    def import_local_corpus(self, payload: ImportLocalKbCorpusRequest) -> ImportLocalKbCorpusResponse:
        if payload.directory != "KB/":
            raise ValueError("Only KB/ is supported for local corpus import")

        scheduled = 0
        processed = 0
        skipped = 0
        failed = 0

        for file_name in payload.files:
            entry = self.local_corpus_index.get(file_name)
            if entry is None:
                failed += 1
                continue
            if payload.authority_filter and entry.authority != payload.authority_filter.value:
                skipped += 1
                continue
            if payload.document_type_filter and entry.document_type != payload.document_type_filter:
                skipped += 1
                continue

            source_path = self._resolve_local_source_path(f"KB/{entry.file_name}")
            if not source_path.exists():
                failed += 1
                continue

            existing_source = self.source_repository.get_source_by_url(entry.source_url)
            if existing_source is not None and not payload.reindex_existing and existing_source["content_hash"]:
                skipped += 1
                continue

            scheduled += 1
            response = self.register_source(self._build_local_register_request(entry))
            try:
                chunk_count = self.ingest_source(self.build_ingest_task(response.source_id))
                if chunk_count == 0:
                    skipped += 1
                else:
                    processed += 1
            except Exception:
                self.source_repository.mark_status(response.source_id, IngestionStatus.FAILED)
                failed += 1

        return ImportLocalKbCorpusResponse(
            scheduled=scheduled,
            processed=processed,
            skipped=skipped,
            failed=failed,
        )

    def list_local_corpus(self) -> list[LocalKbCorpusItem]:
        return [
            LocalKbCorpusItem(
                file_name=entry.file_name,
                source_url=entry.source_url,
                source_title=entry.source_title,
                authority=entry.authority,
                document_type=entry.document_type,
                uso_expediente=entry.uso_expediente,
                priority_level=entry.priority_level,
                normative_weight=entry.normative_weight,
                jurisprudence_preference=entry.jurisprudence_preference,
                precedent_level=entry.precedent_level,
                validation_basis=list(entry.validation_basis),
                publisher_name=entry.publisher_name,
                co_authorities=list(entry.co_authorities),
                topic_tags=list(entry.topic_tags),
            )
            for entry in self.local_corpus_index.values()
        ]

    def build_refresh_task(self, payload: KbRefreshTask) -> KbRefreshTask:
        return payload

    def run_refresh(self, payload: KbRefreshTask) -> RefreshKbSourcesResponse:
        candidates = self.source_repository.list_sources_for_refresh(
            payload.authority.value,
            payload.limit,
            payload.active_only,
        )
        processed = 0
        skipped = 0
        failed = 0
        for candidate in candidates:
            task = KbIngestTask(
                source_id=candidate["id"],
                authority=candidate["authority"],
                source_url=candidate["source_url"],
            )
            try:
                chunks = self.ingest_source(task)
                if chunks == 0:
                    skipped += 1
                else:
                    processed += 1
            except Exception:
                self.source_repository.mark_status(candidate["id"], IngestionStatus.FAILED)
                failed += 1
        return RefreshKbSourcesResponse(
            scheduled=len(candidates),
            processed=processed,
            skipped=skipped,
            failed=failed,
        )

    def _validate_remote_source_url(self, source_url: str) -> None:
        parsed = urlparse(source_url)
        if parsed.netloc not in self.settings.kb_allowed_domains:
            raise ValueError("KB source domain is not allowed")
        if not any(source_url.startswith(prefix) for prefix in self.settings.kb_allowed_source_prefixes):
            raise ValueError("KB source URL is outside the curated allowlist")

    def _build_local_register_request(self, entry: LocalKbCorpusEntry) -> RegisterKbSourceRequest:
        return RegisterKbSourceRequest(
            source_url=entry.source_url,
            source_title=entry.source_title,
            authority=entry.authority,
            document_type=entry.document_type,
            metadata={
                "jurisdiction": entry.jurisdiction,
                "source_origin": "local_seed",
                "source_path": f"KB/{entry.file_name}",
                "publisher_name": entry.publisher_name,
                "filing_authority": entry.filing_authority,
                "co_authorities": list(entry.co_authorities),
                "uso_expediente": entry.uso_expediente,
                "priority_level": entry.priority_level,
                "normative_weight": entry.normative_weight,
                "jurisprudence_preference": entry.jurisprudence_preference,
                "precedent_level": entry.precedent_level,
                "validation_basis": list(entry.validation_basis),
                "topic_tags": list(entry.topic_tags),
            },
        )

    def _extract_local_source(self, *, source_path: str | None, source_url: str) -> tuple[str, str]:
        if not source_path:
            raise ValueError("Local KB source is missing metadata.source_path")
        file_path = self._resolve_local_source_path(source_path)
        if not file_path.exists():
            raise ValueError(f"Local KB source file does not exist: {source_path}")
        content = file_path.read_bytes()
        content_type = "application/pdf" if file_path.suffix.lower() == ".pdf" else "text/plain"
        normalized_text = self.content_extraction_service.extract(content_type, content, source_url=source_url)
        return content_type, normalized_text

    def _resolve_local_source_path(self, source_path: str) -> Path:
        relative_path = Path(source_path)
        if relative_path.parts and relative_path.parts[0] == "KB":
            return self.settings.kb_local_seed_directory.parent / relative_path
        return self.settings.kb_local_seed_directory / relative_path

    def _extract_title(self, html: str) -> str | None:
        return self.content_extraction_service.extract_title(html)