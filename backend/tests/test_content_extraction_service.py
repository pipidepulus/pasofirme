from src.services.content_extraction_service import ContentExtractionService
from src.services.ocr_validation_error import OcrQualityValidationError


def test_extract_html_strips_navigation_and_preserves_main_content() -> None:
    service = ContentExtractionService()
    html = """
    <html>
      <head><title>Normativa ICBF</title></head>
      <body>
        <nav>Menu principal</nav>
        <main>
          <h1>Lineamiento</h1>
          <p>Requisito 1</p>
          <p>Requisito 2</p>
        </main>
        <footer>Pie de pagina</footer>
      </body>
    </html>
    """

    extracted = service.extract("text/html", html)

    assert "Menu principal" not in extracted
    assert "Pie de pagina" not in extracted
    assert "Lineamiento" in extracted
    assert "Requisito 1" in extracted
    assert service.extract_title(html) == "Normativa ICBF"


def test_extract_icbf_html_removes_known_noise_sections() -> None:
    service = ContentExtractionService()
    html = """
    <html>
      <body>
        <main>
          <h1>Normativa Institucional</h1>
          <p>Ruta administrativa para alimentos.</p>
          <h2>Atención en línea a la ciudadanía</h2>
          <p>WhatsApp</p>
          <p>Disponible lunes a viernes.</p>
          <p>PBX: +57 601 4377630</p>
        </main>
      </body>
    </html>
    """

    extracted = service.extract("text/html", html, source_url="https://www.icbf.gov.co/cargues/avance/index.html")

    assert "Ruta administrativa para alimentos." in extracted
    assert "Atención en línea a la ciudadanía" not in extracted
    assert "WhatsApp" not in extracted
    assert "PBX" not in extracted


def test_extract_pdf_uses_ocr_fallback_when_native_text_is_empty(monkeypatch) -> None:
    service = ContentExtractionService()

    class FakePage:
        def extract_text(self):
            return ""

    class FakeReader:
        def __init__(self, stream):
            self.pages = [FakePage()]

    monkeypatch.setattr("src.services.content_extraction_service.PdfReader", FakeReader)
    monkeypatch.setattr(service, "_ocr_pdf_fallback", lambda payload: "Texto OCR")

    extracted = service.extract("application/pdf", b"%PDF-1.4 fake")

    assert extracted == "Texto OCR"


def test_validate_ocr_text_quality_rejects_low_signal_output() -> None:
  service = ContentExtractionService()

  try:
    service._validate_ocr_text_quality("x1")
  except OcrQualityValidationError as exc:
    assert "Documento invalido por calidad" in str(exc)
  else:
    raise AssertionError("Expected OcrQualityValidationError")


def test_validate_ocr_text_quality_accepts_minimal_useful_output() -> None:
  service = ContentExtractionService()

  extracted = service._validate_ocr_text_quality("Maria Perez 123456")

  assert extracted == "Maria Perez 123456"