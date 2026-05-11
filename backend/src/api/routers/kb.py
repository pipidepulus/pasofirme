from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from src.core.config import Settings, get_settings
from src.core.database import get_db_session
from src.repositories.kb_repository import KbChunkRepository
from src.repositories.kb_source_repository import KbSourceRepository
from src.schemas.kb import (
    CiteKbRequest,
    ImportLocalKbCorpusRequest,
    ImportLocalKbCorpusResponse,
    IngestKbSourceResponse,
    KbCitation,
    KbIngestTask,
    KbRefreshTask,
    LocalKbCorpusItem,
    KbSourceDetail,
    RefreshKbSourcesRequest,
    RefreshKbSourcesResponse,
    RegisterKbSourceRequest,
    RegisterKbSourceResponse,
    SearchKbRequest,
    SearchKbResult,
)
from src.services.kb_ingestion_service import KbIngestionService
from src.services.kb_service import KbService
from src.services.embedding_service import EmbeddingService
from src.services.content_extraction_service import ContentExtractionService
from src.workers.kb_ingestion_worker import enqueue_kb_ingest
from src.workers.kb_refresh_worker import enqueue_kb_refresh


router = APIRouter(tags=["knowledge-base"])


def get_kb_service(session: Session = Depends(get_db_session)) -> KbService:
    source_repository = KbSourceRepository(session)
    chunk_repository = KbChunkRepository(session)
    return KbService(source_repository, chunk_repository, EmbeddingService(get_settings()))


def get_kb_ingestion_service(
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> KbIngestionService:
    source_repository = KbSourceRepository(session)
    chunk_repository = KbChunkRepository(session)
    kb_service = KbService(source_repository, chunk_repository, EmbeddingService(settings))
    return KbIngestionService(settings, source_repository, kb_service, ContentExtractionService())


@router.post("/search-kb", response_model=list[SearchKbResult])
def search_kb(
    payload: SearchKbRequest,
    kb_service: KbService = Depends(get_kb_service),
) -> list[SearchKbResult]:
    return kb_service.search_kb(payload)


@router.post("/cite-kb", response_model=list[KbCitation])
def cite_kb(
    payload: CiteKbRequest,
    kb_service: KbService = Depends(get_kb_service),
) -> list[KbCitation]:
    return kb_service.cite_kb(payload)


@router.post("/kb/sources", response_model=RegisterKbSourceResponse, status_code=status.HTTP_201_CREATED)
def register_kb_source(
    payload: RegisterKbSourceRequest,
    ingestion_service: KbIngestionService = Depends(get_kb_ingestion_service),
) -> RegisterKbSourceResponse:
    try:
        return ingestion_service.register_source(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/kb/sources/{source_id}/ingest", response_model=IngestKbSourceResponse)
def ingest_kb_source(
    source_id: UUID,
    ingestion_service: KbIngestionService = Depends(get_kb_ingestion_service),
) -> IngestKbSourceResponse:
    try:
        task = ingestion_service.build_ingest_task(source_id)
        enqueue_kb_ingest(task)
        return IngestKbSourceResponse(source_id=source_id, status="processing")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.post("/kb/refresh", response_model=RefreshKbSourcesResponse)
def refresh_kb_sources(
    payload: RefreshKbSourcesRequest,
    ingestion_service: KbIngestionService = Depends(get_kb_ingestion_service),
) -> RefreshKbSourcesResponse:
    task = ingestion_service.build_refresh_task(KbRefreshTask.model_validate(payload.model_dump()))
    preview = ingestion_service.preview_refresh(task)
    try:
        enqueue_kb_refresh(task)
        return preview
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.post("/kb/import-local", response_model=ImportLocalKbCorpusResponse)
def import_local_kb_corpus(
    payload: ImportLocalKbCorpusRequest,
    ingestion_service: KbIngestionService = Depends(get_kb_ingestion_service),
) -> ImportLocalKbCorpusResponse:
    try:
        return ingestion_service.import_local_corpus(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/kb/local-corpus", response_model=list[LocalKbCorpusItem])
def list_local_kb_corpus(
    ingestion_service: KbIngestionService = Depends(get_kb_ingestion_service),
) -> list[LocalKbCorpusItem]:
    return ingestion_service.list_local_corpus()


@router.get("/kb/sources", response_model=list[KbSourceDetail])
def list_kb_sources(
    session: Session = Depends(get_db_session),
) -> list[KbSourceDetail]:
    repository = KbSourceRepository(session)
    return [KbSourceDetail.model_validate(item) for item in repository.list_sources()]


@router.get("/kb/sources/{source_id}", response_model=KbSourceDetail)
def get_kb_source(
    source_id: UUID,
    session: Session = Depends(get_db_session),
) -> KbSourceDetail:
    repository = KbSourceRepository(session)
    source = repository.get_source(source_id)
    if source is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="KB source not found")
    return KbSourceDetail.model_validate(source)


@router.post("/kb/sources/{source_id}/reindex", response_model=dict[str, int])
def reindex_kb_source(
    source_id: UUID,
    kb_service: KbService = Depends(get_kb_service),
) -> dict[str, int]:
    try:
        chunk_count = kb_service.reindex_source(source_id)
        return {"chunk_count": chunk_count}
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.delete("/kb/sources/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
def deactivate_kb_source(
    source_id: UUID,
    session: Session = Depends(get_db_session),
) -> Response:
    repository = KbSourceRepository(session)
    repository.deactivate_source(source_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)