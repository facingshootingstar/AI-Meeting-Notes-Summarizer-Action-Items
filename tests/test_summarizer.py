"""
Unit tests for the Summarizer module.
Tests use mocked OpenAI API to avoid real API calls.
"""

import json
import pytest
from unittest.mock import MagicMock, patch

from src.summarizer import Summarizer


@pytest.fixture
def mock_openai_response():
    """Create a mock OpenAI API response."""
    return {
        "executive_summary": "The team discussed Q2 roadmap progress and beta launch timeline.",
        "detailed_summary": "The meeting covered three main areas: API migration status, payment integration issues, and customer bug reports.",
        "key_topics": [
            "Q2 Roadmap",
            "Beta Launch",
            "Payment Integration",
            "Customer Bug Reports",
        ],
        "key_decisions": [
            {
                "decision": "Prioritize Stripe payment fixes this week",
                "made_by": "Sarah",
                "context": "Payment integration blocking beta launch",
            },
            {
                "decision": "Delay data export fix to next sprint",
                "made_by": "Sarah",
                "context": "Payment fixes are higher priority",
            },
        ],
        "sentiment": "mixed",
        "speakers": [
            {
                "name": "Sarah",
                "key_points": ["Led the meeting", "Assigned action items"],
            },
            {
                "name": "Maria",
                "key_points": ["Reported API migration at 65%", "Flagged payment issues"],
            },
        ],
    }


@pytest.fixture
def summarizer():
    """Create a Summarizer with mocked API key."""
    with patch.object(Summarizer, "__init__", lambda self, **kwargs: None):
        s = Summarizer.__new__(Summarizer)
        s.api_key = "test-key"
        s.model = "gpt-4o"
        s.style = "concise"
        s.client = MagicMock()
        return s


class TestSummarizer:
    """Tests for the Summarizer class."""

    def test_summarize_single_chunk(self, summarizer, mock_openai_response):
        """Test summarization of a short transcript (single chunk)."""
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(message=MagicMock(content=json.dumps(mock_openai_response)))
        ]
        summarizer.client.chat.completions.create.return_value = mock_response

        transcript = "Sarah: Let's discuss the Q2 roadmap.\nMaria: The API migration is 65% complete."

        result = summarizer.summarize(transcript, ["Sarah", "Maria"])

        assert "executive_summary" in result
        assert "Q2" in result["executive_summary"] or len(result["executive_summary"]) > 0
        assert len(result["key_topics"]) > 0
        assert len(result["key_decisions"]) > 0
        assert result["sentiment"] in ["positive", "neutral", "negative", "mixed"]

    def test_summarize_empty_transcript(self, summarizer):
        """Test that empty transcript raises ValueError."""
        with pytest.raises(ValueError, match="empty"):
            summarizer.summarize("")

    def test_summarize_whitespace_transcript(self, summarizer):
        """Test that whitespace-only transcript raises ValueError."""
        with pytest.raises(ValueError, match="empty"):
            summarizer.summarize("   \n\n  ")

    def test_chunk_text_short(self, summarizer):
        """Test that short text is not chunked."""
        text = "Short meeting notes."
        chunks = summarizer._chunk_text(text, 6000)
        assert len(chunks) == 1
        assert chunks[0] == text

    def test_chunk_text_long(self, summarizer):
        """Test that long text is split into multiple chunks."""
        # Create text longer than max_chars (6000 * 4 = 24000 chars)
        text = "\n".join([f"Line {i}: " + "x" * 100 for i in range(300)])
        chunks = summarizer._chunk_text(text, 6000)
        assert len(chunks) > 1

    def test_parse_json_response_valid(self, summarizer):
        """Test parsing a valid JSON response."""
        response = json.dumps({
            "executive_summary": "Test summary",
            "key_topics": ["topic1"],
        })
        result = summarizer._parse_json_response(response)
        assert result["executive_summary"] == "Test summary"
        assert "key_topics" in result

    def test_parse_json_response_with_defaults(self, summarizer):
        """Test that missing keys get default values."""
        response = json.dumps({"executive_summary": "Only this field"})
        result = summarizer._parse_json_response(response)

        assert result["executive_summary"] == "Only this field"
        assert result["detailed_summary"] == ""
        assert result["key_topics"] == []
        assert result["sentiment"] == "neutral"

    def test_parse_json_response_invalid(self, summarizer):
        """Test parsing invalid JSON raises ValueError."""
        with pytest.raises((json.JSONDecodeError, ValueError)):
            summarizer._parse_json_response("not json at all")

    def test_api_key_required(self):
        """Test that missing API key raises ValueError."""
        with patch.dict("os.environ", {"OPENAI_API_KEY": ""}, clear=False):
            with pytest.raises(ValueError, match="API key"):
                Summarizer(api_key="")


class TestSummarizerStyles:
    """Tests for different summary styles."""

    def test_concise_style(self, summarizer, mock_openai_response):
        summarizer.style = "concise"
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(message=MagicMock(content=json.dumps(mock_openai_response)))
        ]
        summarizer.client.chat.completions.create.return_value = mock_response

        result = summarizer.summarize("Test transcript content.")
        assert result is not None

    def test_executive_style(self, summarizer, mock_openai_response):
        summarizer.style = "executive"
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(message=MagicMock(content=json.dumps(mock_openai_response)))
        ]
        summarizer.client.chat.completions.create.return_value = mock_response

        result = summarizer.summarize("Test transcript content.")
        assert result is not None
