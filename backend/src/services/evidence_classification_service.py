from __future__ import annotations

import re

from src.schemas.cases import EvidenceType


class EvidenceClassificationService:
    chat_patterns = [
        re.compile(pattern, flags=re.IGNORECASE)
        for pattern in [
            r"whatsapp",
            r"mensaje",
            r"escribi[oó]",
            r"\d{1,2}:\d{2}",
            r"\b(?:a\. m\.|p\. m\.|am|pm)\b",
            r"videollamada",
        ]
    ]

    def classify(
        self,
        *,
        evidence_type: EvidenceType,
        mime_type: str | None,
        extracted_text: str | None,
        description: str | None,
        file_name: str | None,
    ) -> dict:
        combined_text = self._normalize(f"{extracted_text or ''} {description or ''}")

        if evidence_type == EvidenceType.CHAT_CAPTURE:
            return self._classify_chat(combined_text, file_name)

        if evidence_type == EvidenceType.IMAGE_DOCUMENT:
            return self._classify_image_document(combined_text, file_name, mime_type)

        return {
            "classification_label": evidence_type.value,
            "classification_confidence": "media",
            "classification_rationale": "Clasificacion directa segun el tipo de evidencia reportado.",
            "annex_title": self._annex_title(evidence_type.value, file_name),
        }

    def _classify_chat(self, text: str, file_name: str | None) -> dict:
        score = sum(1 for pattern in self.chat_patterns if pattern.search(text))
        if score >= 3:
            label = "captura_chat_whatsapp"
            confidence = "alta"
            rationale = "La OCR detecto una estructura fuerte de mensajeria instantanea con horas y referencias conversacionales."
        elif score >= 1:
            label = "captura_chat_mensajeria"
            confidence = "media"
            rationale = "La OCR detecto indicios de chat, pero la clasificacion debe revisarse manualmente."
        else:
            label = "captura_chat_no_verificada"
            confidence = "baja"
            rationale = "La OCR no detecto suficientes rasgos conversacionales para una atribucion fuerte."
        return {
            "classification_label": label,
            "classification_confidence": confidence,
            "classification_rationale": rationale,
            "annex_title": self._annex_title(label, file_name),
        }

    def _classify_image_document(self, text: str, file_name: str | None, mime_type: str | None) -> dict:
        rules = [
            (r"registro civil", "registro_civil_escaneado", "alta", "La OCR detecto referencias propias del registro civil."),
            (r"cedula|c[eé]dula|tarjeta de identidad|documento de identidad", "documento_identidad_escaneado", "alta", "La OCR detecto expresiones propias de identificacion personal."),
            (r"factura|recibo|valor pagado|total a pagar|cuenta de cobro", "soporte_gasto_escaneado", "media", "La OCR detecto patrones de factura o recibo."),
            (r"consignaci[oó]n|transferencia|comprobante|nequi|daviplata", "soporte_pago_escaneado", "media", "La OCR detecto rasgos de comprobante de pago o transferencia."),
        ]
        for pattern, label, confidence, rationale in rules:
            if re.search(pattern, text, flags=re.IGNORECASE):
                return {
                    "classification_label": label,
                    "classification_confidence": confidence,
                    "classification_rationale": rationale,
                    "annex_title": self._annex_title(label, file_name),
                }
        return {
            "classification_label": "imagen_documental_general",
            "classification_confidence": "media" if (mime_type or "").startswith("image/") else "baja",
            "classification_rationale": "La imagen fue procesada con OCR pero no coincide con una subclase documental dominante.",
            "annex_title": self._annex_title("imagen_documental_general", file_name),
        }

    @staticmethod
    def _annex_title(label: str, file_name: str | None) -> str:
        base = label.replace("_", " ")
        return f"{base} - {file_name}" if file_name else base

    @staticmethod
    def _normalize(value: str) -> str:
        return re.sub(r"\s+", " ", value).strip().lower()