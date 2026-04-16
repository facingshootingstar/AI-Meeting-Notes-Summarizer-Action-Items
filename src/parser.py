"""
Transcript parser for VTT, SRT, and plain-text meeting transcripts.
Handles Zoom, Microsoft Teams, Google Meet, and generic formats.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

from config.settings import SUPPORTED_TRANSCRIPT_FORMATS

logger = logging.getLogger(__name__)


class TranscriptParser:
    """Parses meeting transcripts from VTT, SRT, and TXT formats."""

    def parse(self, file_path: str | Path) -> dict:
        """
        Parse a transcript file and return structured data.

        Args:
            file_path: Path to the transcript file.

        Returns:
            dict with keys:
                - text: Cleaned full transcript
                - speakers: List of unique speaker names found
                - segments: List of {speaker, text, timestamp} dicts
                - format: Detected file format
        """
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"Transcript file not found: {file_path}")

        suffix = file_path.suffix.lower()
        if suffix not in SUPPORTED_TRANSCRIPT_FORMATS:
            raise ValueError(
                f"Unsupported transcript format: {suffix}. "
                f"Supported: {SUPPORTED_TRANSCRIPT_FORMATS}"
            )

        raw_content = file_path.read_text(encoding="utf-8")

        if suffix == ".vtt":
            return self._parse_vtt(raw_content)
        elif suffix == ".srt":
            return self._parse_srt(raw_content)
        else:
            return self._parse_txt(raw_content)

    def parse_text(self, text: str) -> dict:
        """Parse transcript from raw text string (auto-detect format)."""
        if text.strip().startswith("WEBVTT"):
            return self._parse_vtt(text)
        elif re.match(r"^\d+\s*\n\d{2}:\d{2}:\d{2}", text.strip()):
            return self._parse_srt(text)
        else:
            return self._parse_txt(text)

    # ── VTT Parser ─────────────────────────────────────────────────────

    def _parse_vtt(self, content: str) -> dict:
        """Parse WebVTT format (Zoom, Teams export)."""
        logger.info("Parsing VTT transcript...")
        segments = []
        speakers = set()

        # Remove header
        content = re.sub(r"^WEBVTT.*?\n\n", "", content, flags=re.DOTALL)

        # Split into cue blocks
        blocks = re.split(r"\n\n+", content.strip())

        for block in blocks:
            lines = block.strip().split("\n")
            if len(lines) < 2:
                continue

            # Find timestamp line
            timestamp_line = None
            text_lines = []
            for line in lines:
                if re.match(r"\d{2}:\d{2}:\d{2}\.\d{3}\s*-->", line):
                    timestamp_line = line
                elif timestamp_line is not None:
                    text_lines.append(line)

            if not timestamp_line or not text_lines:
                continue

            # Extract timestamp
            ts_match = re.match(
                r"(\d{2}:\d{2}:\d{2}\.\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}\.\d{3})",
                timestamp_line
            )
            start_time = ts_match.group(1) if ts_match else ""

            full_text = " ".join(text_lines).strip()

            # Extract speaker (common format: "Speaker Name: text")
            speaker = ""
            text = full_text
            speaker_match = re.match(r"^([A-Za-z\s.\-']+):\s*(.+)$", full_text)
            if speaker_match:
                speaker = speaker_match.group(1).strip()
                text = speaker_match.group(2).strip()
                speakers.add(speaker)

            segments.append({
                "speaker": speaker,
                "text": text,
                "timestamp": start_time,
            })

        full_text = self._build_full_text(segments)
        logger.info(f"VTT parsed: {len(segments)} segments, {len(speakers)} speakers")

        return {
            "text": full_text,
            "speakers": sorted(speakers),
            "segments": segments,
            "format": "vtt",
        }

    # ── SRT Parser ─────────────────────────────────────────────────────

    def _parse_srt(self, content: str) -> dict:
        """Parse SRT subtitle format."""
        logger.info("Parsing SRT transcript...")
        segments = []
        speakers = set()

        blocks = re.split(r"\n\n+", content.strip())

        for block in blocks:
            lines = block.strip().split("\n")
            if len(lines) < 3:
                continue

            # Line 1: sequence number, Line 2: timestamps, Line 3+: text
            ts_match = re.match(
                r"(\d{2}:\d{2}:\d{2},\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2},\d{3})",
                lines[1]
            )
            if not ts_match:
                continue

            start_time = ts_match.group(1).replace(",", ".")
            full_text = " ".join(lines[2:]).strip()

            # Remove HTML tags
            full_text = re.sub(r"<[^>]+>", "", full_text)

            speaker = ""
            text = full_text
            speaker_match = re.match(r"^([A-Za-z\s.\-']+):\s*(.+)$", full_text)
            if speaker_match:
                speaker = speaker_match.group(1).strip()
                text = speaker_match.group(2).strip()
                speakers.add(speaker)

            segments.append({
                "speaker": speaker,
                "text": text,
                "timestamp": start_time,
            })

        full_text = self._build_full_text(segments)
        logger.info(f"SRT parsed: {len(segments)} segments, {len(speakers)} speakers")

        return {
            "text": full_text,
            "speakers": sorted(speakers),
            "segments": segments,
            "format": "srt",
        }

    # ── Plain Text Parser ──────────────────────────────────────────────

    def _parse_txt(self, content: str) -> dict:
        """Parse plain text transcript (with or without speaker labels)."""
        logger.info("Parsing plain text transcript...")
        segments = []
        speakers = set()

        lines = content.strip().split("\n")

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Try to extract speaker: "Speaker Name: text" or "[Speaker Name] text"
            speaker = ""
            text = line

            # Format: "Name: text"
            match = re.match(r"^([A-Za-z\s.\-']{2,30}):\s+(.+)$", line)
            if match:
                speaker = match.group(1).strip()
                text = match.group(2).strip()
                speakers.add(speaker)
            else:
                # Format: "[Name] text" or "(Name) text"
                match2 = re.match(r"^[\[\(]([A-Za-z\s.\-']+)[\]\)]\s*(.+)$", line)
                if match2:
                    speaker = match2.group(1).strip()
                    text = match2.group(2).strip()
                    speakers.add(speaker)

            segments.append({
                "speaker": speaker,
                "text": text,
                "timestamp": "",
            })

        full_text = self._build_full_text(segments)
        logger.info(f"TXT parsed: {len(segments)} segments, {len(speakers)} speakers")

        return {
            "text": full_text,
            "speakers": sorted(speakers),
            "segments": segments,
            "format": "txt",
        }

    # ── Helpers ─────────────────────────────────────────────────────────

    @staticmethod
    def _build_full_text(segments: list[dict]) -> str:
        """Build a clean full-text transcript from segments."""
        lines = []
        for seg in segments:
            if seg["speaker"]:
                lines.append(f"{seg['speaker']}: {seg['text']}")
            else:
                lines.append(seg["text"])
        return "\n".join(lines)
