try:
    import dramatiq
except ImportError:
    dramatiq = None

from src.core.config import get_settings
from src.core.queue import broker as _broker  # noqa: F401
from src.core.database import SessionLocal
from src.queues.queue_names import KB_REFRESH_QUEUE
from src.repositories.kb_repository import KbChunkRepository
from src.repositories.kb_source_repository import KbSourceRepository
from src.schemas.kb import KbRefreshTask
from src.services.content_extraction_service import ContentExtractionService
from src.services.embedding_service import EmbeddingService
from src.services.kb_ingestion_service import KbIngestionService
from src.services.kb_service import KbService


def _run_refresh(payload: KbRefreshTask) -> None:
    session = SessionLocal()
    try:
        source_repository = KbSourceRepository(session)
        chunk_repository = KbChunkRepository(session)
        settings = get_settings()
        kb_service = KbService(source_repository, chunk_repository, EmbeddingService(settings))
        service = KbIngestionService(settings, source_repository, kb_service, ContentExtractionService())
        service.run_refresh(payload)
    finally:
        session.close()


if dramatiq is not None:

    @dramatiq.actor(queue_name=KB_REFRESH_QUEUE)
    def kb_refresh_actor(authority: str, active_only: bool, limit: int) -> None:
        _run_refresh(KbRefreshTask(authority=authority, active_only=active_only, limit=limit))


def enqueue_kb_refresh(payload: KbRefreshTask) -> None:
    if dramatiq is None:
        raise RuntimeError("dramatiq is required to enqueue kb.refresh tasks")
    kb_refresh_actor.send(**payload.model_dump(mode="json"))