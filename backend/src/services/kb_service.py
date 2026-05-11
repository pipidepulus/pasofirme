from hashlib import md5
import re
from uuid import UUID

from src.repositories.kb_repository import KbChunkRepository
from src.repositories.kb_source_repository import KbSourceRepository
from src.schemas.kb import CiteKbRequest, KbCitation, SearchKbRequest, SearchKbResult
from src.services.embedding_service import EmbeddingService


class KbService:
    _FOUNDATIONAL_USO_EXPEDIENTE = {"fundamento_principal", "soporte_procedimental"}
    _EXCLUDED_CITATION_DOCUMENT_TYPES = {
        "modelo_demanda",
        "cartilla_institucional",
        "guia_pedagogica",
        "modulo_formacion_judicial",
        "documento_comparativo",
    }
    _QUERY_STOPWORDS = {
        "a",
        "al",
        "ante",
        "bajo",
        "con",
        "contra",
        "de",
        "del",
        "desde",
        "el",
        "en",
        "entre",
        "hacia",
        "la",
        "las",
        "los",
        "para",
        "por",
        "que",
        "se",
        "sin",
        "sobre",
        "su",
        "sus",
        "un",
        "una",
        "y",
    }

    _DOCUMENT_TYPE_PRIORITY = {
        "sentencia": 0.16,
        "jurisprudencia": 0.16,
        "providencia_judicial": 0.16,
        "constitucion": 0.13,
        "codigo_especial": 0.12,
        "codigo_sustantivo": 0.12,
        "codigo_procesal": 0.12,
        "ley_especial": 0.1,
        "ley_procesal": 0.1,
        "ley_modificatoria": 0.09,
        "circular_administrativa": 0.03,
        "concepto_juridico": 0.02,
        "lineamiento_tecnico": 0.01,
        "guia_pedagogica": 0.01,
        "modulo_formacion_judicial": 0.01,
        "cartilla_institucional": 0.0,
        "documento_comparativo": -0.01,
    }

    _AUTHORITY_PRIORITY = {
        "CORTE_CONSTITUCIONAL": 0.09,
        "CORTE_SUPREMA_JUSTICIA": 0.09,
        "CONSEJO_ESTADO": 0.09,
        "ESTADO_COLOMBIANO": 0.07,
        "CONGRESO_REPUBLICA": 0.07,
        "ICBF": 0.015,
        "MINJUSTICIA": 0.01,
        "MINJUSTICIA_PNUD": 0.005,
        "SUPER_SUBSIDIO_FAMILIAR": 0.005,
        "CONSEJO_SUPERIOR_JUDICATURA": 0.005,
        "MATERIAL_INSTITUCIONAL_NO_IDENTIFICADO": -0.01,
        "AUTOR_DOCTRINAL_NO_OFICIAL": -0.02,
    }

    _NORMATIVE_WEIGHT_PRIORITY = {
        "maxima": 0.03,
        "alta": 0.02,
        "media": 0.01,
        "media_baja": 0.0,
        "baja": -0.005,
    }

    _JURISPRUDENCE_PREFERENCE_PRIORITY = {
        "preferente": 0.08,
        "complementaria": 0.03,
    }

    _PRECEDENT_LEVEL_PRIORITY = {
        "alta_corte": 0.04,
        "tribunal": 0.02,
        "juzgado": 0.01,
        "analitica": 0.005,
    }

    def __init__(
        self,
        source_repository: KbSourceRepository,
        chunk_repository: KbChunkRepository,
        embedding_service: EmbeddingService,
    ) -> None:
        self.source_repository = source_repository
        self.chunk_repository = chunk_repository
        self.embedding_service = embedding_service

    def search_kb(self, payload: SearchKbRequest) -> list[SearchKbResult]:
        query_embedding = self.embedding_service.embed_query(payload.query)
        results = self.chunk_repository.search_chunks(query_embedding, payload)
        ranked_results = self._rank_results(results)
        return [SearchKbResult.model_validate(item) for item in ranked_results]

    def cite_kb(self, payload: CiteKbRequest) -> list[KbCitation]:
        search_payload = SearchKbRequest.model_validate(payload.model_dump()).model_copy(
            update={"top_k": min(payload.top_k * 3, 20)}
        )
        results = self.search_kb(search_payload)
        foundational_unique: list[SearchKbResult] = []
        foundational_duplicates: list[SearchKbResult] = []
        contextual_unique: list[SearchKbResult] = []
        contextual_duplicates: list[SearchKbResult] = []
        seen_foundational_sources: set[str] = set()
        seen_contextual_sources: set[str] = set()

        for result in results:
            if result.metadata.document_type in self._EXCLUDED_CITATION_DOCUMENT_TYPES:
                continue

            quote = self._compact_quote(result.chunk, payload.query, result.metadata.source_title)
            if self._is_unusable_quote(quote):
                continue

            candidate = SearchKbResult.model_validate(
                {
                    "source": result.source,
                    "chunk": quote,
                    "score": result.score,
                    "metadata": result.metadata.model_dump(),
                }
            )

            if self._is_foundational_citation(candidate):
                if candidate.metadata.source_url in seen_foundational_sources:
                    foundational_duplicates.append(candidate)
                else:
                    foundational_unique.append(candidate)
                    seen_foundational_sources.add(candidate.metadata.source_url)
            else:
                if candidate.metadata.source_url in seen_contextual_sources:
                    contextual_duplicates.append(candidate)
                else:
                    contextual_unique.append(candidate)
                    seen_contextual_sources.add(candidate.metadata.source_url)

        final_results = (foundational_unique + foundational_duplicates)[: payload.top_k]
        if not final_results:
            final_results = (contextual_unique + contextual_duplicates)[: payload.top_k]

        return [
            KbCitation(
                quote=result.chunk,
                source_title=result.metadata.source_title,
                source_url=result.metadata.source_url,
                document_type=result.metadata.document_type,
                authority=result.metadata.authority,
                jurisdiction=result.metadata.jurisdiction,
                score=result.score,
                required_for=result.metadata.required_for,
                stage=result.metadata.stage,
                jurisprudence_preference=result.metadata.jurisprudence_preference,
                precedent_level=result.metadata.precedent_level,
            )
            for result in final_results
        ]

    def reindex_source(self, source_id: UUID) -> int:
        source = self.source_repository.get_source(source_id)
        if source is None:
            raise ValueError("KB source not found")
        raw_text = source["raw_text"]
        if not raw_text:
            raise ValueError("KB source has no normalized content to chunk")

        chunks = self._chunk_text(
            raw_text=raw_text,
            source_url=source["source_url"],
            source_title=source["source_title"] or source["source_url"],
            document_type=source["document_type"],
            authority=source["authority"],
            jurisdiction=source["jurisdiction"],
            metadata=source["metadata"] or {},
        )
        embeddings = self.embedding_service.embed_documents([chunk["chunk"] for chunk in chunks])
        for chunk, embedding in zip(chunks, embeddings, strict=True):
            chunk["embedding"] = embedding
        return self.chunk_repository.replace_chunks(source_id, chunks)

    def _rank_results(self, results: list[dict]) -> list[dict]:
        ranked = sorted(
            results,
            key=lambda item: self._composite_result_score(item),
            reverse=True,
        )

        unique_sources: list[dict] = []
        duplicate_sources: list[dict] = []
        seen_sources: set[str] = set()

        for item in ranked:
            source_url = str(item.get("metadata", {}).get("source_url") or "")
            if source_url and source_url not in seen_sources:
                unique_sources.append(item)
                seen_sources.add(source_url)
            else:
                duplicate_sources.append(item)

        return unique_sources + duplicate_sources

    def _composite_result_score(self, item: dict) -> float:
        metadata = item.get("metadata", {})
        document_type = str(metadata.get("document_type") or "")
        authority = str(metadata.get("authority") or "")
        normative_weight = str(metadata.get("normative_weight") or "")
        jurisprudence_preference = str(metadata.get("jurisprudence_preference") or "")
        precedent_level = str(metadata.get("precedent_level") or "")
        validation_basis = metadata.get("validation_basis") or []

        score = float(item.get("score") or 0.0)
        score += self._DOCUMENT_TYPE_PRIORITY.get(document_type, 0.0)
        score += self._AUTHORITY_PRIORITY.get(authority, 0.0)
        score += self._NORMATIVE_WEIGHT_PRIORITY.get(normative_weight, 0.0)
        score += self._JURISPRUDENCE_PREFERENCE_PRIORITY.get(jurisprudence_preference, 0.0)
        score += self._PRECEDENT_LEVEL_PRIORITY.get(precedent_level, 0.0)
        score += self._validation_basis_bonus(validation_basis)
        return score

    @staticmethod
    def _validation_basis_bonus(validation_basis: list[str] | tuple[str, ...]) -> float:
        basis = {str(item).lower() for item in validation_basis}
        if {"jurisprudencia", "sentencia", "precedente"} & basis:
            return 0.03
        if {"constitucion", "codigo", "ley"} & basis:
            return 0.015
        if {"lineamiento", "guia"} & basis:
            return -0.003
        if {"doctrina"} & basis:
            return -0.01
        return 0.0

    def _compact_quote(self, chunk: str, query: str, source_title: str) -> str:
        cleaned_lines: list[str] = []
        title_normalized = self._normalize_text(source_title)

        for raw_line in chunk.splitlines():
            line = re.sub(r"\s+", " ", raw_line).strip(" -\t")
            if not line:
                continue
            line = self._strip_title_prefix(line, source_title)
            if not line:
                continue
            normalized_line = self._normalize_text(line)
            if normalized_line == title_normalized:
                continue
            if self._is_noise_line(line, normalized_line):
                continue
            cleaned_lines.append(line)

        compact_text = re.sub(r"\s+", " ", " ".join(cleaned_lines)).strip()
        if not compact_text:
            compact_text = re.sub(r"\s+", " ", chunk).strip()

        excerpt = self._select_relevant_excerpt(compact_text, query)
        return excerpt or compact_text[:360].strip()

    def _select_relevant_excerpt(self, text: str, query: str) -> str:
        if len(text) <= 360:
            return text

        keywords = self._extract_query_keywords(query)
        sentences = [segment.strip() for segment in re.split(r"(?<=[\.!?;])\s+", text) if segment.strip()]
        if not sentences:
            return text[:360].strip()

        best_excerpt = sentences[0]
        best_score = float("-inf")

        for start in range(len(sentences)):
            excerpt = sentences[start]
            for end in range(start, min(start + 2, len(sentences))):
                if end > start:
                    excerpt = f"{excerpt} {sentences[end]}"
                candidate = excerpt.strip()
                if len(candidate) > 420:
                    break
                score = self._excerpt_score(candidate, keywords)
                if score > best_score:
                    best_score = score
                    best_excerpt = candidate

        best_excerpt = best_excerpt.strip()
        if len(best_excerpt) > 360:
            best_excerpt = best_excerpt[:357].rstrip(" ,;:") + "..."
        return best_excerpt

    def _excerpt_score(self, excerpt: str, keywords: set[str]) -> float:
        normalized_excerpt = self._normalize_text(excerpt)
        hits = sum(1 for keyword in keywords if keyword in normalized_excerpt)
        legal_density = sum(normalized_excerpt.count(token) for token in {"alimento", "cuota", "menor", "obligacion", "incumpl"})
        length_penalty = max(0, len(excerpt) - 320) / 200
        return hits * 3 + legal_density * 0.3 - length_penalty

    def _extract_query_keywords(self, query: str) -> set[str]:
        terms = re.findall(r"[a-zA-ZáéíóúÁÉÍÓÚñÑ]{4,}", query.casefold())
        return {term for term in terms if term not in self._QUERY_STOPWORDS}

    @staticmethod
    def _normalize_text(value: str) -> str:
        return re.sub(r"\s+", " ", value).strip().casefold()

    def _is_noise_line(self, line: str, normalized_line: str) -> bool:
        if re.search(r"https?://|www\.", line, re.IGNORECASE):
            return True
        if re.fullmatch(r"p[aá]gina\s+\d+(\s+de\s+\d+)?", normalized_line):
            return True
        if re.fullmatch(r"\d+(\.\d+)?", normalized_line):
            return True
        if normalized_line.startswith(("radicado ", "radicado:", "expediente ", "expediente:")):
            return True
        if len(line.split()) <= 14 and line.upper() == line and any(char.isalpha() for char in line):
            return True
        if re.search(r"x{4,}", normalized_line):
            return True
        return False

    def _is_foundational_citation(self, result: SearchKbResult) -> bool:
        document_type = str(result.metadata.document_type or "")
        uso_expediente = str(getattr(result.metadata, "uso_expediente", "") or "")
        authority = str(result.metadata.authority or "")

        if document_type in self._EXCLUDED_CITATION_DOCUMENT_TYPES:
            return False
        if uso_expediente and uso_expediente not in self._FOUNDATIONAL_USO_EXPEDIENTE:
            return False
        if authority in {"MATERIAL_INSTITUCIONAL_NO_IDENTIFICADO", "AUTOR_DOCTRINAL_NO_OFICIAL"} and document_type not in {
            "constitucion",
            "codigo_especial",
            "codigo_sustantivo",
            "codigo_procesal",
            "ley_especial",
            "ley_procesal",
            "ley_modificatoria",
            "sentencia",
            "jurisprudencia",
            "providencia_judicial",
        }:
            return False
        return True

    @staticmethod
    def _is_unusable_quote(quote: str) -> bool:
        normalized = quote.strip()
        if not normalized:
            return True
        if re.search(r"X{4,}|x{4,}", normalized):
            return True
        if len(re.findall(r"[A-Za-zÁÉÍÓÚáéíóúÑñ]", normalized)) < 12:
            return True
        return False

    def _strip_title_prefix(self, line: str, source_title: str) -> str:
        compact_title = self._compact_alnum(source_title)
        compact_prefix = self._compact_alnum(line[: max(len(source_title) * 2, 80)])
        title_tokens = [
            self._compact_alnum(token)
            for token in re.findall(r"[a-zA-ZáéíóúÁÉÍÓÚñÑ]{4,}", source_title)
            if len(token) >= 4
        ]
        matching_tokens = sum(1 for token in title_tokens if token and token in compact_prefix)
        has_title_prefix = compact_title and compact_prefix.startswith(
            compact_title[: max(12, min(len(compact_title), 28))]
        )
        if has_title_prefix or matching_tokens >= 2:
            marker = re.search(
                r"\b(Lo|La|Las|El|Los|Cuando|Si|Con todo|Para|En|Toda|Todo|Deber[aá]|Puede|Podr[aá])\b",
                line,
            )
            if marker and marker.start() > 12:
                return line[marker.start() :].strip(" ,;:-")
        return line

    @staticmethod
    def _compact_alnum(value: str) -> str:
        return re.sub(r"[^a-z0-9áéíóúñ]", "", value.casefold())

    def _chunk_text(
        self,
        *,
        raw_text: str,
        source_url: str,
        source_title: str,
        document_type: str,
        authority: str,
        jurisdiction: str,
        metadata: dict,
    ) -> list[dict]:
        fragments: list[str] = []
        current: list[str] = []
        current_size = 0

        for paragraph in [piece.strip() for piece in raw_text.split("\n") if piece.strip()]:
            paragraph_size = len(paragraph)
            if current and current_size + paragraph_size > 1200:
                fragments.append("\n\n".join(current))
                current = [paragraph]
                current_size = paragraph_size
                continue
            current.append(paragraph)
            current_size += paragraph_size

        if current:
            fragments.append("\n\n".join(current))

        return [
            {
                "chunk": fragment,
                "metadata": {
                    "source_url": source_url,
                    "source_title": source_title,
                    "document_type": document_type,
                    "authority": authority,
                    "jurisdiction": jurisdiction,
                    "stage": metadata.get("stage"),
                    "required_for": metadata.get("required_for"),
                    "requirement_code": metadata.get("requirement_code")
                    or md5(fragment.encode("utf-8")).hexdigest()[:12],
                },
            }
            for fragment in fragments
        ]