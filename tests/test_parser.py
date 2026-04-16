"""
Unit tests for the TranscriptParser module.
"""

import pytest
from src.parser import TranscriptParser


@pytest.fixture
def parser():
    return TranscriptParser()


# ── Plain Text Tests ───────────────────────────────────────────────────

class TestTxtParser:
    """Tests for plain text transcript parsing."""

    def test_parse_with_speakers(self, parser):
        text = (
            "Alice: Good morning everyone.\n"
            "Bob: Morning Alice. Let's get started.\n"
            "Alice: First item on the agenda is the Q2 report.\n"
        )
        result = parser.parse_text(text)

        assert result["format"] == "txt"
        assert len(result["segments"]) == 3
        assert "Alice" in result["speakers"]
        assert "Bob" in result["speakers"]
        assert result["segments"][0]["speaker"] == "Alice"
        assert "Good morning" in result["segments"][0]["text"]

    def test_parse_without_speakers(self, parser):
        text = (
            "The meeting started at 9am.\n"
            "We discussed the quarterly budget.\n"
            "Everyone agreed to move forward.\n"
        )
        result = parser.parse_text(text)

        assert result["format"] == "txt"
        assert len(result["segments"]) == 3
        assert len(result["speakers"]) == 0

    def test_parse_mixed_lines(self, parser):
        text = (
            "Manager: Let's review the numbers.\n"
            "The revenue was up 15%.\n"
            "Dev Lead: I'll share the technical report.\n"
        )
        result = parser.parse_text(text)

        assert len(result["segments"]) == 3
        assert "Manager" in result["speakers"]
        assert "Dev Lead" in result["speakers"]

    def test_parse_empty_text(self, parser):
        result = parser.parse_text("")
        assert result["format"] == "txt"
        assert len(result["segments"]) == 0

    def test_bracket_speaker_format(self, parser):
        text = "[John] Let me share an update on the project.\n"
        result = parser.parse_text(text)

        assert "John" in result["speakers"]
        assert result["segments"][0]["speaker"] == "John"

    def test_full_text_reconstruction(self, parser):
        text = "Sarah: Hello.\nJames: Hi there.\n"
        result = parser.parse_text(text)

        assert "Sarah: Hello." in result["text"]
        assert "James: Hi there." in result["text"]


# ── VTT Tests ──────────────────────────────────────────────────────────

class TestVttParser:
    """Tests for WebVTT transcript parsing."""

    def test_parse_vtt_with_speakers(self, parser):
        vtt = (
            "WEBVTT\n\n"
            "00:00:01.000 --> 00:00:05.000\n"
            "Alice: Good morning everyone.\n\n"
            "00:00:06.000 --> 00:00:10.000\n"
            "Bob: Let's start the meeting.\n"
        )
        result = parser.parse_text(vtt)

        assert result["format"] == "vtt"
        assert len(result["segments"]) == 2
        assert "Alice" in result["speakers"]
        assert "Bob" in result["speakers"]

    def test_parse_vtt_timestamps(self, parser):
        vtt = (
            "WEBVTT\n\n"
            "00:01:30.000 --> 00:01:35.000\n"
            "Speaker: Test message.\n"
        )
        result = parser.parse_text(vtt)
        assert result["segments"][0]["timestamp"] == "00:01:30.000"

    def test_parse_vtt_no_speakers(self, parser):
        vtt = (
            "WEBVTT\n\n"
            "00:00:01.000 --> 00:00:05.000\n"
            "This is a generic subtitle line.\n"
        )
        result = parser.parse_text(vtt)
        assert len(result["segments"]) == 1
        assert result["segments"][0]["speaker"] == ""


# ── SRT Tests ──────────────────────────────────────────────────────────

class TestSrtParser:
    """Tests for SRT subtitle parsing."""

    def test_parse_srt_basic(self, parser):
        srt = (
            "1\n"
            "00:00:01,000 --> 00:00:05,000\n"
            "Alice: Welcome to the meeting.\n\n"
            "2\n"
            "00:00:06,000 --> 00:00:10,000\n"
            "Bob: Thanks for joining.\n"
        )
        result = parser.parse_text(srt)

        assert result["format"] == "srt"
        assert len(result["segments"]) == 2
        assert "Alice" in result["speakers"]

    def test_parse_srt_timestamp_conversion(self, parser):
        srt = (
            "1\n"
            "00:05:30,500 --> 00:05:35,000\n"
            "Test line.\n"
        )
        result = parser.parse_text(srt)
        # SRT commas should be converted to dots
        assert "." in result["segments"][0]["timestamp"]

    def test_parse_srt_html_tags_removed(self, parser):
        srt = (
            "1\n"
            "00:00:01,000 --> 00:00:05,000\n"
            "<b>Bold text</b> and <i>italic</i>.\n"
        )
        result = parser.parse_text(srt)
        assert "<b>" not in result["segments"][0]["text"]
        assert "Bold text" in result["segments"][0]["text"]


# ── File Parsing Tests ─────────────────────────────────────────────────

class TestFileParsing:
    """Tests for parsing from file paths."""

    def test_parse_sample_txt(self, parser, tmp_path):
        sample = tmp_path / "test.txt"
        sample.write_text("Alice: Hello.\nBob: Hi.\n", encoding="utf-8")

        result = parser.parse(sample)
        assert result["format"] == "txt"
        assert len(result["segments"]) == 2

    def test_file_not_found(self, parser):
        with pytest.raises(FileNotFoundError):
            parser.parse("/nonexistent/file.txt")

    def test_unsupported_format(self, parser, tmp_path):
        sample = tmp_path / "test.docx"
        sample.write_text("content", encoding="utf-8")

        with pytest.raises(ValueError, match="Unsupported"):
            parser.parse(sample)
