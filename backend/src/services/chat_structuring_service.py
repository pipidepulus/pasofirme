from __future__ import annotations

import re


class ChatStructuringService:
    line_pattern = re.compile(r"^\s*([A-ZÁÉÍÓÚÑ][\wÁÉÍÓÚÑáéíóúñ ]{1,40})\s*:\s*(.+?)\s*$")
    date_patterns = [
        re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b"),
        re.compile(r"\b\d{1,2}-\d{1,2}-\d{2,4}\b"),
        re.compile(r"\b(?:hoy|ayer|lunes|martes|miercoles|miércoles|jueves|viernes|sabado|sábado|domingo)\b", re.IGNORECASE),
    ]
    time_pattern = re.compile(r"\b\d{1,2}:\d{2}\s*(?:a\.\s*m\.|p\.\s*m\.|am|pm)?\b", re.IGNORECASE)
    payment_promise_pattern = re.compile(
        r"\b(?:pago|pagar[eé]?|consigno|consignar[eé]?|transfer[íi]re?|transferencia|nequi|daviplata|te mando|te envio|mañana pago|despues pago)\b",
        re.IGNORECASE,
    )

    def structure(self, text: str | None) -> dict | None:
        if not text or not text.strip():
            return None

        lines = [line.strip() for line in text.splitlines() if line.strip()]
        interlocutors: list[str] = []
        key_messages: list[str] = []
        payment_promises: list[str] = []
        dates = self._collect_unique(lines, self.date_patterns)
        times = self._collect_unique(lines, [self.time_pattern])

        for line in lines:
            match = self.line_pattern.match(line)
            if match:
                speaker = match.group(1).strip()
                message = match.group(2).strip()
                if speaker not in interlocutors:
                    interlocutors.append(speaker)
                if len(key_messages) < 5:
                    key_messages.append(f"{speaker}: {message}")
                if self.payment_promise_pattern.search(message):
                    payment_promises.append(f"{speaker}: {message}")
            elif self.payment_promise_pattern.search(line):
                payment_promises.append(line)
                if len(key_messages) < 5:
                    key_messages.append(line)

        if not key_messages:
            key_messages = lines[:5]

        return {
            "interlocutors": interlocutors,
            "dates": dates,
            "times": times,
            "key_messages": key_messages[:5],
            "payment_promises": payment_promises[:5],
        }

    @staticmethod
    def _collect_unique(lines: list[str], patterns: list[re.Pattern[str]]) -> list[str]:
        collected: list[str] = []
        for line in lines:
            for pattern in patterns:
                for match in pattern.findall(line):
                    value = match if isinstance(match, str) else " ".join(part for part in match if part)
                    normalized = value.strip()
                    if normalized and normalized not in collected:
                        collected.append(normalized)
        return collected[:10]