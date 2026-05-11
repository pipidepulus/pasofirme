from src.services.narrative_moderation_service import NarrativeModerationService


def test_narrative_moderation_allows_profane_narrative_without_blocking() -> None:
    service = NarrativeModerationService()

    result = service.evaluate("Ese hp me dijo que no me iba a pagar nada del niño.")

    assert result["moderation_scope"] == "user_narrative"
    assert result["should_block"] is False
    assert result["evidentiary_language_allowed"] is True
    assert result["contains_profanity"] is True


def test_narrative_moderation_flags_threatening_narrative_without_blocking() -> None:
    service = NarrativeModerationService()

    result = service.evaluate("Me dijo por llamada que me va a pegar si sigo cobrandole.")

    assert result["should_block"] is False
    assert result["contains_threats"] is True