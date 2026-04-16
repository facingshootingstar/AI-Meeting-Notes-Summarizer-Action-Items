"""
Unit tests for the ActionExtractor module.
Tests use mocked OpenAI API to avoid real API calls.
"""

import json
import pytest
from unittest.mock import MagicMock, patch

from src.action_extractor import ActionExtractor
from src.models import Priority


@pytest.fixture
def mock_action_response():
    """Create a mock API response with action items."""
    return {
        "action_items": [
            {
                "id": 1,
                "task": "Share dashboard mockups in Figma channel",
                "owner": "James",
                "due_date": "2025-04-18",
                "priority": "medium",
                "context": "I'll drop them in there by end of day Friday",
            },
            {
                "id": 2,
                "task": "Coordinate with DevOps for staging environment setup",
                "owner": "James",
                "due_date": "2025-04-22",
                "priority": "high",
                "context": "Can you coordinate with DevOps to get that staging environment set up by next Tuesday?",
            },
            {
                "id": 3,
                "task": "Fix Stripe payment integration critical issues",
                "owner": "Maria",
                "due_date": "2025-04-16",
                "priority": "high",
                "context": "I'll put everything else on hold and focus on the Stripe integration",
            },
            {
                "id": 4,
                "task": "Review Maria's payment fix PRs",
                "owner": "James",
                "due_date": None,
                "priority": "medium",
                "context": "I'll block time specifically for reviews on Tuesday and Wednesday",
            },
            {
                "id": 5,
                "task": "Create JIRA tickets for bug reports",
                "owner": "James",
                "due_date": "2025-04-14",
                "priority": "low",
                "context": "I'll have those tickets created by end of day today",
            },
            {
                "id": 6,
                "task": "Prepare stakeholder demo script",
                "owner": "Maria",
                "due_date": "2025-04-21",
                "priority": "medium",
                "context": "I'll draft the demo script by next Monday",
            },
        ]
    }


@pytest.fixture
def extractor():
    """Create an ActionExtractor with mocked API key."""
    with patch.object(ActionExtractor, "__init__", lambda self, **kwargs: None):
        e = ActionExtractor.__new__(ActionExtractor)
        e.api_key = "test-key"
        e.model = "gpt-4o"
        e.client = MagicMock()
        return e


class TestActionExtractor:
    """Tests for action item extraction."""

    def test_extract_action_items(self, extractor, mock_action_response):
        """Test successful extraction of action items."""
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(message=MagicMock(content=json.dumps(mock_action_response)))
        ]
        extractor.client.chat.completions.create.return_value = mock_response

        transcript = "James: I'll share the mockups by Friday.\nSarah: Maria, prioritize the Stripe fixes."
        result = extractor.extract(transcript, ["Sarah", "James", "Maria"])

        assert len(result) == 6
        assert all(hasattr(item, "task") for item in result)
        assert all(hasattr(item, "owner") for item in result)
        assert all(hasattr(item, "priority") for item in result)

    def test_action_item_owners(self, extractor, mock_action_response):
        """Test that owners are correctly assigned."""
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(message=MagicMock(content=json.dumps(mock_action_response)))
        ]
        extractor.client.chat.completions.create.return_value = mock_response

        result = extractor.extract("Test transcript", ["James", "Maria"])

        owners = {item.owner for item in result}
        assert "James" in owners
        assert "Maria" in owners

    def test_action_item_priorities(self, extractor, mock_action_response):
        """Test that priorities are correctly parsed."""
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(message=MagicMock(content=json.dumps(mock_action_response)))
        ]
        extractor.client.chat.completions.create.return_value = mock_response

        result = extractor.extract("Test transcript")

        priorities = {item.priority for item in result}
        assert Priority.HIGH in priorities
        assert Priority.MEDIUM in priorities
        assert Priority.LOW in priorities

    def test_extract_empty_transcript(self, extractor):
        """Test that empty transcript returns no action items."""
        result = extractor.extract("")
        assert result == []

    def test_extract_whitespace_transcript(self, extractor):
        """Test that whitespace-only transcript returns no action items."""
        result = extractor.extract("   \n\n  ")
        assert result == []

    def test_malformed_api_response(self, extractor):
        """Test handling of malformed API response."""
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(message=MagicMock(content="not valid json"))
        ]
        extractor.client.chat.completions.create.return_value = mock_response

        result = extractor.extract("Some transcript text.")
        assert result == []

    def test_missing_action_items_key(self, extractor):
        """Test handling of response without action_items key."""
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(message=MagicMock(content=json.dumps({"other": "data"})))
        ]
        extractor.client.chat.completions.create.return_value = mock_response

        result = extractor.extract("Some transcript text.")
        assert result == []

    def test_api_key_required(self):
        """Test that missing API key raises ValueError."""
        with patch.dict("os.environ", {"OPENAI_API_KEY": ""}, clear=False):
            with pytest.raises(ValueError, match="API key"):
                ActionExtractor(api_key="")


class TestPriorityParsing:
    """Tests for priority string parsing."""

    def test_parse_standard_priorities(self, extractor):
        assert extractor._parse_priority("high") == Priority.HIGH
        assert extractor._parse_priority("medium") == Priority.MEDIUM
        assert extractor._parse_priority("low") == Priority.LOW

    def test_parse_alternative_names(self, extractor):
        assert extractor._parse_priority("critical") == Priority.HIGH
        assert extractor._parse_priority("urgent") == Priority.HIGH
        assert extractor._parse_priority("normal") == Priority.MEDIUM

    def test_parse_case_insensitive(self, extractor):
        assert extractor._parse_priority("HIGH") == Priority.HIGH
        assert extractor._parse_priority("Medium") == Priority.MEDIUM
        assert extractor._parse_priority("LOW") == Priority.LOW

    def test_parse_unknown_defaults_medium(self, extractor):
        assert extractor._parse_priority("unknown") == Priority.MEDIUM
        assert extractor._parse_priority("") == Priority.MEDIUM
