class OcrQualityValidationError(ValueError):
    def __init__(
        self,
        message: str = "Documento invalido por calidad. No se pudo extraer texto util del OCR. Sube una imagen o PDF mas nitido, completo y bien encuadrado.",
    ) -> None:
        super().__init__(message)


class OcrUnavailableError(RuntimeError):
    def __init__(
        self,
        message: str = "OCR no disponible en este entorno. Intenta mas tarde o carga un archivo con texto digital embebido.",
    ) -> None:
        super().__init__(message)