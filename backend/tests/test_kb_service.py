from uuid import uuid4

from src.schemas.kb import Authority, CiteKbRequest, SearchKbRequest
from src.services.kb_service import KbService


class FakeSourceRepository:
    def __init__(self, source: dict | None = None) -> None:
        self.source = source

    def get_source(self, source_id):
        return self.source


class FakeChunkRepository:
    def __init__(self) -> None:
        self.replaced_chunks = None
        self.search_results = [
            {
                "source": "https://www.icbf.gov.co/cargues/avance/index.html",
                "chunk": "Texto normativo relevante",
                "score": 0.99,
                "metadata": {
                    "source_url": "https://www.icbf.gov.co/cargues/avance/index.html",
                    "source_title": "Ley 2220 de 2022",
                    "document_type": "ley_especial",
                    "authority": "CONGRESO_REPUBLICA",
                    "jurisdiction": "CO",
                },
            }
        ]

    def replace_chunks(self, source_id, chunks):
        self.replaced_chunks = chunks
        return len(chunks)

    def search_chunks(self, query_embedding, payload):
        assert payload.document_type in {None, "ley_especial"}
        return self.search_results[: payload.top_k]


class FakeEmbeddingService:
    def embed_query(self, text: str):
        return [0.1, 0.2, 0.3]

    def embed_documents(self, texts: list[str]):
        return [[0.1, 0.2, 0.3] for _ in texts]


def test_reindex_source_generates_embeddings_for_chunks() -> None:
    source_repository = FakeSourceRepository(
        {
            "id": uuid4(),
            "source_url": "https://www.icbf.gov.co/cargues/avance/index.html",
            "source_title": "Ley 2220 de 2022",
            "document_type": "ley_especial",
            "authority": "CONGRESO_REPUBLICA",
            "jurisdiction": "CO",
            "metadata": {"stage": "pre_demanda"},
            "raw_text": "Primera regla\n\nSegunda regla",
        }
    )
    chunk_repository = FakeChunkRepository()
    service = KbService(source_repository, chunk_repository, FakeEmbeddingService())

    count = service.reindex_source(uuid4())

    assert count == 1
    assert chunk_repository.replaced_chunks is not None
    assert chunk_repository.replaced_chunks[0]["embedding"] == [0.1, 0.2, 0.3]


def test_search_kb_returns_valid_results() -> None:
    service = KbService(FakeSourceRepository(), FakeChunkRepository(), FakeEmbeddingService())

    results = service.search_kb(SearchKbRequest(query="alimentos", top_k=1))

    assert len(results) == 1
    assert results[0].metadata.authority == "CONGRESO_REPUBLICA"


def test_search_kb_accepts_filters() -> None:
    service = KbService(FakeSourceRepository(), FakeChunkRepository(), FakeEmbeddingService())

    results = service.search_kb(
        SearchKbRequest(
            query="alimentos",
            top_k=1,
            document_type="ley_especial",
            stage="pre_demanda",
            required_for="demanda",
            authority=Authority.CONGRESO_REPUBLICA,
        )
    )

    assert len(results) == 1


def test_cite_kb_returns_expediente_ready_citations() -> None:
    service = KbService(FakeSourceRepository(), FakeChunkRepository(), FakeEmbeddingService())

    citations = service.cite_kb(
        CiteKbRequest(query="alimentos", top_k=1, authority=Authority.CONGRESO_REPUBLICA)
    )

    assert len(citations) == 1
    assert citations[0].quote == "Texto normativo relevante"
    assert citations[0].source_url == "https://www.icbf.gov.co/cargues/avance/index.html"


def test_search_kb_prioritizes_primary_normative_sources_over_secondary_support() -> None:
    chunk_repository = FakeChunkRepository()
    chunk_repository.search_results = [
        {
            "source": "kb://local/concepto-icbf-25-2021",
            "chunk": "Concepto administrativo sobre cuota alimentaria.",
            "score": 0.53,
            "metadata": {
                "source_url": "kb://local/concepto-icbf-25-2021",
                "source_title": "Concepto ICBF 0000025 de 2021",
                "document_type": "concepto_juridico",
                "authority": "ICBF",
                "jurisdiction": "CO",
                "normative_weight": "media",
                "validation_basis": ["concepto"],
            },
        },
        {
            "source": "kb://local/codigo-infancia-1098",
            "chunk": "El incumplimiento de la obligación alimentaria genera responsabilidad penal.",
            "score": 0.49,
            "metadata": {
                "source_url": "kb://local/codigo-infancia-1098",
                "source_title": "Código de Infancia y Adolescencia",
                "document_type": "codigo_especial",
                "authority": "CONGRESO_REPUBLICA",
                "jurisdiction": "CO",
                "normative_weight": "alta",
                "validation_basis": ["codigo"],
            },
        },
    ]

    service = KbService(FakeSourceRepository(), chunk_repository, FakeEmbeddingService())

    results = service.search_kb(SearchKbRequest(query="alimentos", top_k=2))

    assert len(results) == 2
    assert results[0].metadata.source_url == "kb://local/codigo-infancia-1098"
    assert results[1].metadata.source_url == "kb://local/concepto-icbf-25-2021"


def test_cite_kb_prefers_distinct_sources_before_repeating_one() -> None:
    chunk_repository = FakeChunkRepository()
    chunk_repository.search_results = [
        {
            "source": "kb://local/codigo-infancia-1098",
            "chunk": "Primera cita del codigo.",
            "score": 0.91,
            "metadata": {
                "source_url": "kb://local/codigo-infancia-1098",
                "source_title": "Código de Infancia y Adolescencia",
                "document_type": "codigo_especial",
                "authority": "CONGRESO_REPUBLICA",
                "jurisdiction": "CO",
            },
        },
        {
            "source": "kb://local/codigo-infancia-1098",
            "chunk": "Segunda cita del mismo codigo.",
            "score": 0.89,
            "metadata": {
                "source_url": "kb://local/codigo-infancia-1098",
                "source_title": "Código de Infancia y Adolescencia",
                "document_type": "codigo_especial",
                "authority": "CONGRESO_REPUBLICA",
                "jurisdiction": "CO",
            },
        },
        {
            "source": "kb://local/ley-1564-2012",
            "chunk": "Cita de la Ley 1564 de 2012.",
            "score": 0.83,
            "metadata": {
                "source_url": "kb://local/ley-1564-2012",
                "source_title": "Ley 1564 de 2012",
                "document_type": "ley_procesal",
                "authority": "CONGRESO_REPUBLICA",
                "jurisdiction": "CO",
            },
        },
    ]

    service = KbService(FakeSourceRepository(), chunk_repository, FakeEmbeddingService())

    citations = service.cite_kb(CiteKbRequest(query="alimentos", top_k=3))

    assert len(citations) == 3
    assert citations[0].source_url == "kb://local/codigo-infancia-1098"
    assert citations[1].source_url == "kb://local/ley-1564-2012"


def test_search_kb_prioritizes_explicit_precedent_metadata_over_administrative_support() -> None:
    chunk_repository = FakeChunkRepository()
    chunk_repository.search_results = [
        {
            "source": "kb://local/concepto-icbf-25-2021",
            "chunk": "Concepto administrativo sobre cuota alimentaria.",
            "score": 0.58,
            "metadata": {
                "source_url": "kb://local/concepto-icbf-25-2021",
                "source_title": "Concepto ICBF 0000025 de 2021",
                "document_type": "concepto_juridico",
                "authority": "ICBF",
                "jurisdiction": "CO",
                "normative_weight": "media",
                "validation_basis": ["concepto"],
            },
        },
        {
            "source": "kb://local/sentencia-c-123-2024",
            "chunk": "La jurisprudencia constitucional exige una protección reforzada del menor acreedor de alimentos.",
            "score": 0.49,
            "metadata": {
                "source_url": "kb://local/sentencia-c-123-2024",
                "source_title": "Sentencia C-123 de 2024",
                "document_type": "sentencia",
                "authority": "CORTE_CONSTITUCIONAL",
                "jurisdiction": "CO",
                "normative_weight": "alta",
                "jurisprudence_preference": "preferente",
                "precedent_level": "alta_corte",
                "validation_basis": ["jurisprudencia", "precedente"],
            },
        },
    ]

    service = KbService(FakeSourceRepository(), chunk_repository, FakeEmbeddingService())

    results = service.search_kb(SearchKbRequest(query="alimentos", top_k=2))

    assert len(results) == 2
    assert results[0].metadata.source_url == "kb://local/sentencia-c-123-2024"
    assert results[0].metadata.jurisprudence_preference == "preferente"


def test_cite_kb_compacts_quotes_and_removes_noisy_headers() -> None:
    chunk_repository = FakeChunkRepository()
    chunk_repository.search_results = [
        {
            "source": "kb://local/sentencia-c-123-2024",
            "chunk": (
                "REPUBLICA DE COLOMBIA\n"
                "Sentencia C-123 de 2024\n"
                "https://www.corteconstitucional.gov.co\n"
                "La obligación alimentaria debe analizarse con enfoque de interés superior del niño. "
                "Cuando existe incumplimiento reiterado de la cuota, el juez puede adoptar medidas de protección reforzada. "
                "El análisis probatorio debe valorar chats y consignaciones parciales."
            ),
            "score": 0.92,
            "metadata": {
                "source_url": "kb://local/sentencia-c-123-2024",
                "source_title": "Sentencia C-123 de 2024",
                "document_type": "sentencia",
                "authority": "CORTE_CONSTITUCIONAL",
                "jurisdiction": "CO",
                "jurisprudence_preference": "preferente",
                "precedent_level": "alta_corte",
                "validation_basis": ["jurisprudencia"],
            },
        }
    ]

    service = KbService(FakeSourceRepository(), chunk_repository, FakeEmbeddingService())

    citations = service.cite_kb(
        CiteKbRequest(query="incumplimiento de cuota alimentaria del menor", top_k=1)
    )

    assert len(citations) == 1
    assert "REPUBLICA DE COLOMBIA" not in citations[0].quote
    assert "https://www.corteconstitucional.gov.co" not in citations[0].quote
    assert "incumplimiento reiterado de la cuota" in citations[0].quote.casefold()


def test_cite_kb_strips_ocr_title_prefix_when_merged_with_excerpt() -> None:
    chunk_repository = FakeChunkRepository()
    chunk_repository.search_results = [
        {
            "source": "kb://local/codigo-infancia-1098",
            "chunk": (
                "CódIgo de la InF anCIa y la a dolesCenCIa 67 "
                "Lo dispuesto en este artículo se aplicará también al ofrecimiento de alimentos a niños, niñas o adolescentes. "
                "El incumplimiento de la obligación alimentaria genera responsabilidad penal."
            ),
            "score": 0.89,
            "metadata": {
                "source_url": "kb://local/codigo-infancia-1098",
                "source_title": "Código de Infancia y Adolescencia",
                "document_type": "codigo_especial",
                "authority": "CONGRESO_REPUBLICA",
                "jurisdiction": "CO",
                "validation_basis": ["codigo"],
            },
        }
    ]

    service = KbService(FakeSourceRepository(), chunk_repository, FakeEmbeddingService())

    citations = service.cite_kb(CiteKbRequest(query="incumplimiento de alimentos", top_k=1))

    assert len(citations) == 1
    assert not citations[0].quote.casefold().startswith("código de la infancia")
    assert citations[0].quote.startswith("Lo dispuesto")


def test_cite_kb_excludes_model_documents_with_placeholders_from_legal_foundations() -> None:
    chunk_repository = FakeChunkRepository()
    chunk_repository.search_results = [
        {
            "source": "kb://local/modelo-demanda-ejecutiva",
            "chunk": (
                "PRIMERA: Librar mandamiento ejecutivo de pago en contra del señor XXXXXXX "
                "identificado con la cédula XXXXXXX y a favor de su hijo menor de edad XXXXXXX."
            ),
            "score": 0.98,
            "metadata": {
                "source_url": "kb://local/modelo-demanda-ejecutiva",
                "source_title": "Modelo de Demanda Ejecutiva",
                "document_type": "modelo_demanda",
                "authority": "MATERIAL_INSTITUCIONAL_NO_IDENTIFICADO",
                "jurisdiction": "CO",
                "normative_weight": "baja",
                "validation_basis": ["doctrina"],
                "uso_expediente": "apoyo_contextual",
            },
        },
        {
            "source": "kb://local/ley-1564-2012",
            "chunk": "La demanda ejecutiva debe acompañarse de título que preste mérito ejecutivo y cumplir las reglas procesales aplicables.",
            "score": 0.72,
            "metadata": {
                "source_url": "kb://local/ley-1564-2012",
                "source_title": "Ley 1564 de 2012",
                "document_type": "ley_procesal",
                "authority": "CONGRESO_REPUBLICA",
                "jurisdiction": "CO",
                "normative_weight": "alta",
                "validation_basis": ["ley"],
                "uso_expediente": "soporte_procedimental",
            },
        },
    ]

    service = KbService(FakeSourceRepository(), chunk_repository, FakeEmbeddingService())

    citations = service.cite_kb(CiteKbRequest(query="demanda ejecutiva de alimentos", top_k=2))

    assert len(citations) == 1
    assert citations[0].source_title == "Ley 1564 de 2012"
    assert "XXXXX" not in citations[0].quote


def test_cite_kb_prefers_foundational_sources_over_contextual_guides() -> None:
    chunk_repository = FakeChunkRepository()
    chunk_repository.search_results = [
        {
            "source": "kb://local/lineamiento-tecnico-icbf",
            "chunk": "El lineamiento técnico describe medidas administrativas internas para protección integral.",
            "score": 0.88,
            "metadata": {
                "source_url": "kb://local/lineamiento-tecnico-icbf",
                "source_title": "Lineamiento Técnico ICBF",
                "document_type": "lineamiento_tecnico",
                "authority": "ICBF",
                "jurisdiction": "CO",
                "normative_weight": "media",
                "validation_basis": ["lineamiento"],
                "uso_expediente": "guia_operativa",
            },
        },
        {
            "source": "kb://local/codigo-infancia-1098",
            "chunk": "Los niños tienen derecho a alimentos y el incumplimiento puede reclamarse por la vía judicial correspondiente.",
            "score": 0.69,
            "metadata": {
                "source_url": "kb://local/codigo-infancia-1098",
                "source_title": "Código de Infancia y Adolescencia",
                "document_type": "codigo_especial",
                "authority": "CONGRESO_REPUBLICA",
                "jurisdiction": "CO",
                "normative_weight": "alta",
                "validation_basis": ["codigo"],
                "uso_expediente": "fundamento_principal",
            },
        },
    ]

    service = KbService(FakeSourceRepository(), chunk_repository, FakeEmbeddingService())

    citations = service.cite_kb(CiteKbRequest(query="fundamento jurídico de alimentos del menor", top_k=2))

    assert len(citations) == 1
    assert citations[0].source_title == "Código de Infancia y Adolescencia"