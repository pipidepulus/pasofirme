from __future__ import annotations

from fastapi import UploadFile

from src.schemas.cases import CaseEvidenceCreateRequest, EvidenceType
from src.services.chat_structuring_service import ChatStructuringService
from src.services.evidence_classification_service import EvidenceClassificationService
from src.services.evidence_moderation_service import EvidenceModerationService
from src.services.audio_normalization_service import AudioNormalizationService
from src.services.audio_transcription_service import AudioTranscriptionService
from src.services.content_extraction_service import ContentExtractionService
from src.services.document_identity_extraction_service import DocumentIdentityExtractionService


class EvidenceAnalysisService:
    def __init__(
        self,
        content_extraction_service: ContentExtractionService,
        audio_transcription_service: AudioTranscriptionService,
        audio_normalization_service: AudioNormalizationService,
        evidence_classification_service: EvidenceClassificationService,
        chat_structuring_service: ChatStructuringService,
        evidence_moderation_service: EvidenceModerationService,
        document_identity_extraction_service: DocumentIdentityExtractionService,
    ) -> None:
        self.content_extraction_service = content_extraction_service
        self.audio_transcription_service = audio_transcription_service
        self.audio_normalization_service = audio_normalization_service
        self.evidence_classification_service = evidence_classification_service
        self.chat_structuring_service = chat_structuring_service
        self.evidence_moderation_service = evidence_moderation_service
        self.document_identity_extraction_service = document_identity_extraction_service

    async def analyze_upload(
        self,
        payload: CaseEvidenceCreateRequest,
        upload: UploadFile | None,
    ) -> dict:
        binary_content: bytes | None = None
        normalized_file_name: str | None = None
        normalized_mime_type: str | None = None
        normalized_binary_content: bytes | None = None
        extracted_text: str | None = None
        transcription_text: str | None = None
        classification_label: str | None = None
        classification_confidence: str | None = None
        classification_rationale: str | None = None
        annex_title: str | None = None
        structured_chat: dict | None = None
        moderation: dict | None = None
        derived_case_data: dict[str, dict] = {}

        if upload is not None:
            binary_content = await upload.read()
            mime_type = upload.content_type or payload.mime_type or "application/octet-stream"

            if payload.evidence_type in {EvidenceType.AUDIO_WHATSAPP, EvidenceType.AUDIO_CASE_NARRATION}:
                normalized_audio = self.audio_normalization_service.normalize_to_mp3(
                    file_name=upload.filename or payload.file_name or "audio.bin",
                    mime_type=mime_type,
                    content=binary_content,
                )
                normalized_file_name = normalized_audio["normalized_file_name"]
                normalized_mime_type = normalized_audio["normalized_mime_type"]
                normalized_binary_content = normalized_audio["normalized_binary_content"]
                transcription_text = self.audio_transcription_service.transcribe(
                    file_name=normalized_file_name or upload.filename or payload.file_name or "audio.bin",
                    mime_type=normalized_mime_type or mime_type,
                    content=normalized_binary_content or binary_content,
                )
                extracted_text = transcription_text
            elif mime_type.startswith("application/pdf") or mime_type.startswith("text/") or mime_type.startswith("image/"):
                extracted_text = self.content_extraction_service.extract(mime_type, binary_content)

        if payload.evidence_type == EvidenceType.FREE_TEXT and payload.description:
            extracted_text = payload.description

        classification = self.evidence_classification_service.classify(
            evidence_type=payload.evidence_type,
            mime_type=upload.content_type if upload is not None else payload.mime_type,
            extracted_text=extracted_text,
            description=payload.description,
            file_name=payload.file_name,
        )
        classification_label = classification["classification_label"]
        classification_confidence = classification["classification_confidence"]
        classification_rationale = classification["classification_rationale"]
        annex_title = classification["annex_title"]

        if payload.evidence_type == EvidenceType.CHAT_CAPTURE:
            structured_chat = self.chat_structuring_service.structure(extracted_text or payload.description)

        moderation = self.evidence_moderation_service.evaluate(
            evidence_type=payload.evidence_type,
            description=payload.description,
            extracted_text=extracted_text,
            transcription_text=transcription_text,
        )
        derived_case_data = self.document_identity_extraction_service.extract(
            evidence_type=payload.evidence_type,
            extracted_text=extracted_text,
        )

        return {
            "binary_content": binary_content,
            "normalized_file_name": normalized_file_name,
            "normalized_mime_type": normalized_mime_type,
            "normalized_binary_content": normalized_binary_content,
            "extracted_text": extracted_text,
            "transcription_text": transcription_text,
            "classification_label": classification_label,
            "classification_confidence": classification_confidence,
            "classification_rationale": classification_rationale,
            "annex_title": annex_title,
            "structured_chat": structured_chat,
            "moderation": moderation,
            "derived_case_data": derived_case_data,
        }
