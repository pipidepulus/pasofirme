import io
import re
from urllib.parse import urlparse

from bs4 import BeautifulSoup
from PIL import Image
from pypdf import PdfReader
import pypdfium2 as pdfium

from src.services.ocr_validation_error import OcrQualityValidationError, OcrUnavailableError

try:
    import pytesseract
except ImportError:
    pytesseract = None


class ContentExtractionService:
    ICBF_NOISE_PATTERNS = [
        re.compile(pattern, flags=re.IGNORECASE)
        for pattern in [
            r"^ultimas noticias$",
            r"^atencion en linea a la ciudadania$",
            r"^actividades de bienestar$",
            r"^agenda institucional$",
            r"^programas y estrategias$",
            r"^enlaces de interes$",
            r"^lineas de atencion$",
            r"^oferta institucional$",
            r"^puntos de atencion$",
            r"^mas noticias nacionales$",
            r"^mas servicios a la ciudadania$",
            r"^chat icbf$",
            r"^videollamada$",
            r"^whatsapp$",
            r"^llamada en linea$",
            r"^solicitudes pqrs$",
            r"^ventanilla de tramites y servicios$",
            r"^disponible .*",
            r"^consultar oferta$",
            r"^consultar datos de contacto$",
        ]
    ]

    def extract(self, content_type: str, content: bytes | str, source_url: str | None = None) -> str:
        if "application/pdf" in content_type:
            return self._extract_pdf(content)
        if content_type.startswith("image/"):
            return self._extract_image(content)
        if "html" in content_type or (isinstance(content, str) and "<html" in content.lower()):
            return self._extract_html(
                content if isinstance(content, str) else content.decode("utf-8", errors="ignore"),
                source_url=source_url,
            )
        if isinstance(content, bytes):
            return content.decode("utf-8", errors="ignore").strip()
        return content.strip()

    def extract_title(self, html: str) -> str | None:
        soup = BeautifulSoup(html, "lxml")
        title = soup.title.string if soup.title and soup.title.string else None
        return self._normalize_whitespace(title) if title else None

    def _extract_html(self, html: str, *, source_url: str | None = None) -> str:
        soup = BeautifulSoup(html, "lxml")
        for selector in ["script", "style", "nav", "footer", "header", "aside", "form"]:
            for node in soup.select(selector):
                node.decompose()
        main = soup.select_one("main") or soup.select_one("article") or soup.body or soup
        text = main.get_text("\n", strip=True)
        normalized = self._normalize_whitespace(text, keep_newlines=True)
        return self._apply_source_specific_cleanup(normalized, source_url=source_url)

    def _extract_pdf(self, content: bytes | str) -> str:
        payload = content if isinstance(content, bytes) else content.encode("utf-8", errors="ignore")
        reader = PdfReader(io.BytesIO(payload))
        pages = [(page.extract_text() or "").strip() for page in reader.pages]
        combined = "\n\n".join(page for page in pages if page)
        if combined:
            return self._normalize_whitespace(combined, keep_newlines=True)
        return self._ocr_pdf_fallback(payload)

    def _ocr_pdf_fallback(self, payload: bytes) -> str:
        if pytesseract is None:
            raise OcrUnavailableError()
        document = pdfium.PdfDocument(io.BytesIO(payload))
        page_texts: list[str] = []
        for page_index in range(len(document)):
            page = document[page_index]
            bitmap = page.render(scale=2.0)
            image = bitmap.to_pil()
            text = pytesseract.image_to_string(image, lang="spa+eng").strip()
            if text:
                page_texts.append(text)
            page.close()
            bitmap.close()
        return self._validate_ocr_text_quality("\n\n".join(page_texts))

    def _extract_image(self, content: bytes | str) -> str:
        if pytesseract is None:
            raise OcrUnavailableError()
        payload = content if isinstance(content, bytes) else content.encode("utf-8", errors="ignore")
        image = Image.open(io.BytesIO(payload))
        text = pytesseract.image_to_string(image, lang="spa+eng").strip()
        return self._validate_ocr_text_quality(text)

    def _validate_ocr_text_quality(self, text: str) -> str:
        normalized = self._normalize_whitespace(text, keep_newlines=True)
        tokens = re.findall(r"[A-Za-z0-9\u00c0-\u017f]{2,}", normalized)
        alphanumeric_count = len(re.findall(r"[A-Za-z0-9\u00c0-\u017f]", normalized))
        alphabetic_token_count = sum(1 for token in tokens if re.search(r"[A-Za-z\u00c0-\u017f]", token))

        if normalized and alphanumeric_count >= 7 and len(tokens) >= 2 and alphabetic_token_count >= 1:
            return normalized

        raise OcrQualityValidationError()

    def _normalize_whitespace(self, text: str | None, *, keep_newlines: bool = False) -> str:
        if not text:
            return ""
        if keep_newlines:
            lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines()]
            return "\n".join(line for line in lines if line)
        return re.sub(r"\s+", " ", text).strip()

    def _apply_source_specific_cleanup(self, text: str, *, source_url: str | None) -> str:
        if not source_url:
            return text
        domain = urlparse(source_url).netloc.lower()
        if "icbf.gov.co" not in domain:
            return text
        cleaned_lines: list[str] = []
        for line in text.splitlines():
            normalized_line = self._ascii_fold(line)
            if any(pattern.match(normalized_line) for pattern in self.ICBF_NOISE_PATTERNS):
                continue
            if "@icbf.gov.co" in normalized_line or normalized_line.startswith("pbx:"):
                continue
            if normalized_line.startswith("linea gratuita nacional"):
                continue
            cleaned_lines.append(line)
        return "\n".join(cleaned_lines).strip()

    @staticmethod
    def _ascii_fold(value: str) -> str:
        replacements = str.maketrans(
            {
                "á": "a",
                "é": "e",
                "í": "i",
                "ó": "o",
                "ú": "u",
                "Á": "a",
                "É": "e",
                "Í": "i",
                "Ó": "o",
                "Ú": "u",
            }
        )
        return value.translate(replacements).lower().strip()