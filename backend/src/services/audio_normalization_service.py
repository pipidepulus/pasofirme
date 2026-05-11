from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path


class AudioNormalizationService:
    def __init__(self, ffmpeg_path: str | None = None) -> None:
        self.ffmpeg_path = ffmpeg_path or shutil.which("ffmpeg") or "ffmpeg"

    def normalize_to_mp3(self, *, file_name: str, mime_type: str | None, content: bytes) -> dict:
        if not content:
            return {
                "normalized_file_name": None,
                "normalized_mime_type": None,
                "normalized_binary_content": None,
            }

        if self._is_mp3(file_name=file_name, mime_type=mime_type):
            return {
                "normalized_file_name": self._to_mp3_name(file_name),
                "normalized_mime_type": "audio/mpeg",
                "normalized_binary_content": content,
            }

        with tempfile.TemporaryDirectory(prefix="pasofirme-audio-") as temp_dir:
            input_path = Path(temp_dir) / (file_name or "audio_input")
            output_path = Path(temp_dir) / self._to_mp3_name(file_name or "audio_input")
            input_path.write_bytes(content)

            command = [
                self.ffmpeg_path,
                "-y",
                "-i",
                str(input_path),
                "-vn",
                "-codec:a",
                "libmp3lame",
                "-q:a",
                "2",
                str(output_path),
            ]
            result = subprocess.run(command, capture_output=True, text=True, check=False)
            if result.returncode != 0 or not output_path.exists():
                raise RuntimeError(result.stderr.strip() or "ffmpeg failed to transcode audio")

            return {
                "normalized_file_name": output_path.name,
                "normalized_mime_type": "audio/mpeg",
                "normalized_binary_content": output_path.read_bytes(),
            }

    @staticmethod
    def _to_mp3_name(file_name: str) -> str:
        path = Path(file_name)
        stem = path.stem or "audio"
        return f"{stem}.mp3"

    @staticmethod
    def _is_mp3(*, file_name: str, mime_type: str | None) -> bool:
        return file_name.lower().endswith(".mp3") or (mime_type or "").lower() in {"audio/mpeg", "audio/mp3"}