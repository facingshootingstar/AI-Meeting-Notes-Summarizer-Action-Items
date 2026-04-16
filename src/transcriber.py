"""
Audio transcription engine using OpenAI Whisper.
Converts meeting audio files (MP3, WAV, M4A, etc.) into text transcripts.
"""

from __future__ import annotations

import logging
from pathlib import Path

from config.settings import (
    WHISPER_MODEL,
    WHISPER_LANGUAGE,
    SUPPORTED_AUDIO_FORMATS,
)

logger = logging.getLogger(__name__)


class Transcriber:
    """Transcribes audio files to text using OpenAI Whisper (local model)."""

    def __init__(self, model_name: str | None = None, language: str | None = None):
        self.model_name = model_name or WHISPER_MODEL
        self.language = language or WHISPER_LANGUAGE
        self._model = None

    def _load_model(self):
        """Lazy-load the Whisper model to avoid heavy import at startup."""
        if self._model is None:
            try:
                import whisper
                logger.info(f"Loading Whisper model: {self.model_name}")
                self._model = whisper.load_model(self.model_name)
                logger.info("Whisper model loaded successfully.")
            except ImportError:
                raise ImportError(
                    "OpenAI Whisper is not installed. "
                    "Install it with: pip install openai-whisper"
                )
        return self._model

    def transcribe(self, audio_path: str | Path) -> dict:
        """
        Transcribe an audio file to text.

        Args:
            audio_path: Path to the audio file.

        Returns:
            dict with keys:
                - text: Full transcript text
                - segments: List of timestamped segments
                - language: Detected language
                - duration: Audio duration in seconds
        """
        audio_path = Path(audio_path)

        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        if audio_path.suffix.lower() not in SUPPORTED_AUDIO_FORMATS:
            raise ValueError(
                f"Unsupported audio format: {audio_path.suffix}. "
                f"Supported: {SUPPORTED_AUDIO_FORMATS}"
            )

        model = self._load_model()

        logger.info(f"Transcribing: {audio_path.name}")
        result = model.transcribe(
            str(audio_path),
            language=self.language,
            verbose=False,
        )

        segments = []
        for seg in result.get("segments", []):
            segments.append({
                "start": round(seg["start"], 2),
                "end": round(seg["end"], 2),
                "text": seg["text"].strip(),
            })

        duration = segments[-1]["end"] if segments else 0

        logger.info(
            f"Transcription complete: {len(segments)} segments, "
            f"{duration:.0f}s duration"
        )

        return {
            "text": result["text"].strip(),
            "segments": segments,
            "language": result.get("language", self.language),
            "duration": duration,
        }

    def transcribe_to_text(self, audio_path: str | Path) -> str:
        """Convenience method — returns only the full transcript text."""
        result = self.transcribe(audio_path)
        return result["text"]

    def transcribe_with_timestamps(self, audio_path: str | Path) -> str:
        """Returns transcript formatted with timestamps for each segment."""
        result = self.transcribe(audio_path)
        lines = []
        for seg in result["segments"]:
            start = self._format_time(seg["start"])
            end = self._format_time(seg["end"])
            lines.append(f"[{start} → {end}]  {seg['text']}")
        return "\n".join(lines)

    @staticmethod
    def _format_time(seconds: float) -> str:
        """Convert seconds to HH:MM:SS format."""
        m, s = divmod(int(seconds), 60)
        h, m = divmod(m, 60)
        return f"{h:02d}:{m:02d}:{s:02d}"
