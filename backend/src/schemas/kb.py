from datetime import date, datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class Authority(StrEnum):
    ESTADO_COLOMBIANO = "ESTADO_COLOMBIANO"
    CONGRESO_REPUBLICA = "CONGRESO_REPUBLICA"
    CORTE_CONSTITUCIONAL = "CORTE_CONSTITUCIONAL"
    CORTE_SUPREMA_JUSTICIA = "CORTE_SUPREMA_JUSTICIA"
    CONSEJO_ESTADO = "CONSEJO_ESTADO"
    ICBF = "ICBF"
    MINJUSTICIA = "MINJUSTICIA"
    MINJUSTICIA_PNUD = "MINJUSTICIA_PNUD"
    CONSEJO_SUPERIOR_JUDICATURA = "CONSEJO_SUPERIOR_JUDICATURA"
    SUPER_SUBSIDIO_FAMILIAR = "SUPER_SUBSIDIO_FAMILIAR"
    MATERIAL_INSTITUCIONAL_NO_IDENTIFICADO = "MATERIAL_INSTITUCIONAL_NO_IDENTIFICADO"
    AUTOR_DOCTRINAL_NO_OFICIAL = "AUTOR_DOCTRINAL_NO_OFICIAL"


class IngestionStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"
    SKIPPED = "skipped"
    MANUAL_REVIEW = "manual_review"


class SearchKbRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1)
    top_k: int = Field(ge=1, le=20, default=5)
    document_type: str | None = None
    stage: str | None = None
    required_for: str | None = None
    authority: Authority | None = None


class SearchKbResultMetadata(BaseModel):
    model_config = ConfigDict(extra="allow")

    source_url: str
    source_title: str
    document_type: str
    authority: str
    jurisdiction: str
    requirement_code: str | None = None
    required_for: str | None = None
    stage: str | None = None
    jurisprudence_preference: str | None = None
    precedent_level: str | None = None


class SearchKbResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str
    chunk: str
    score: float
    metadata: SearchKbResultMetadata


class CiteKbRequest(SearchKbRequest):
    model_config = ConfigDict(extra="forbid")


class KbCitation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    quote: str
    source_title: str
    source_url: str
    document_type: str
    authority: str
    jurisdiction: str
    score: float
    required_for: str | None = None
    stage: str | None = None
    jurisprudence_preference: str | None = None
    precedent_level: str | None = None


class RegisterKbSourceMetadata(BaseModel):
    model_config = ConfigDict(extra="allow")

    jurisdiction: str
    source_origin: str | None = None
    source_path: str | None = None
    publisher_name: str | None = None
    filing_authority: str | None = None
    co_authorities: list[str] = Field(default_factory=list)
    uso_expediente: str | None = None
    priority_level: str | None = None
    normative_weight: str | None = None
    jurisprudence_preference: str | None = None
    precedent_level: str | None = None
    validation_basis: list[str] = Field(default_factory=list)
    topic_tags: list[str] = Field(default_factory=list)
    stage: str | None = None
    required_for: str | None = None


class RegisterKbSourceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_url: str
    source_title: str
    authority: Authority
    document_type: str
    metadata: RegisterKbSourceMetadata


class RegisterKbSourceResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: UUID
    ingestion_status: IngestionStatus


class IngestKbSourceResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: UUID
    status: IngestionStatus


class RefreshKbSourcesRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    authority: Authority
    limit: int = Field(ge=1, le=200, default=50)
    active_only: bool = True


class RefreshKbSourcesResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scheduled: int
    processed: int = 0
    skipped: int = 0
    failed: int = 0


class KbSourceDetail(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: UUID
    authority: str
    source_domain: str
    source_url: str
    source_title: str | None = None
    document_type: str
    jurisdiction: str
    filing_authority: str | None = None
    effective_date: date | None = None
    published_at: datetime | None = None
    last_crawled_at: datetime | None = None
    content_hash: str | None = None
    ingestion_status: IngestionStatus
    active: bool
    metadata: dict


class KbIngestTask(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: UUID
    authority: str
    source_url: str


class KbRefreshTask(BaseModel):
    model_config = ConfigDict(extra="forbid")

    authority: Authority
    active_only: bool = True
    limit: int = Field(ge=1, le=200, default=50)


class ImportLocalKbCorpusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    directory: str = Field(default="KB/")
    files: list[str] = Field(min_length=1)
    reindex_existing: bool = False
    authority_filter: Authority | None = None
    document_type_filter: str | None = None


class ImportLocalKbCorpusResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scheduled: int
    processed: int = 0
    skipped: int = 0
    failed: int = 0


class LocalKbCorpusItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    file_name: str
    source_url: str
    source_title: str
    authority: str
    document_type: str
    uso_expediente: str
    priority_level: str
    normative_weight: str
    jurisprudence_preference: str | None = None
    precedent_level: str | None = None
    validation_basis: list[str]
    publisher_name: str | None = None
    co_authorities: list[str] = Field(default_factory=list)
    topic_tags: list[str] = Field(default_factory=list)