Matriz de Modelos y Herramientas Vigentes – Pasofirme

1. Propósito
Este archivo documenta únicamente los modelos y herramientas activas en el runtime vigente.

2. Implementado hoy

| Tarea | Herramienta / modelo | Estado |
|---|---|---|
| Embeddings del knowledge base | `text-embedding-3-large` | `implemented` |
| Transcripción de audio | `gpt-4o-mini-transcribe` | `implemented` |
| Limpieza HTML | `beautifulsoup4` + `lxml` | `implemented` |
| Extracción PDF nativa | `pypdf` | `implemented` |
| OCR fallback | `pytesseract` + `pypdfium2` | `implemented` |
| Conversión de audio | `ffmpeg` | `implemented` |
| Exportación Word | `python-docx` | `implemented` |

3. Regla
Un modelo o herramienta no debe figurar como vigente para runtime si todavía no participa en una capacidad implementada del repositorio.
