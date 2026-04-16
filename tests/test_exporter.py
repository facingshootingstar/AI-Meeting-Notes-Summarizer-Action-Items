"""
Unit tests for the Exporter module.
"""

import json
import pytest
from pathlib import Path

from src.exporter import Exporter
from src.models import (
    MeetingSummary,
    MeetingMetadata,
    ActionItem,
    KeyDecision,
    Speaker,
    Priority,
)


@pytest.fixture
def sample_summary():
    """Create a sample MeetingSummary for testing."""
    return MeetingSummary(
        metadata=MeetingMetadata(
            title="Weekly Product Sync",
            date="2025-04-14",
            duration_minutes=45,
            participants=["Sarah", "James", "Maria"],
            source_file="sample_transcript.txt",
            source_type="transcript",
        ),
        executive_summary="The team discussed Q2 roadmap progress, beta launch risks, and customer issues.",
        detailed_summary="Three main topics were covered in this 45-minute meeting.",
        key_topics=["Q2 Roadmap", "Beta Launch", "Payment Integration"],
        key_decisions=[
            KeyDecision(
                decision="Prioritize Stripe payment fixes",
                made_by="Sarah",
                context="Blocking beta launch",
            ),
        ],
        action_items=[
            ActionItem(
                id=1,
                task="Share dashboard mockups in Figma",
                owner="James",
                due_date="2025-04-18",
                priority=Priority.MEDIUM,
                context="I'll drop them in there by end of day Friday",
            ),
            ActionItem(
                id=2,
                task="Fix Stripe payment integration",
                owner="Maria",
                due_date="2025-04-16",
                priority=Priority.HIGH,
                context="Focus on Stripe integration",
            ),
            ActionItem(
                id=3,
                task="Create JIRA tickets for bug reports",
                owner="James",
                priority=Priority.LOW,
                context="By end of day today",
            ),
        ],
        speakers=[
            Speaker(name="Sarah", key_points=["Led the meeting", "Assigned tasks"]),
            Speaker(name="Maria", key_points=["Reported API migration at 65%"]),
        ],
        sentiment="mixed",
        raw_transcript="Sample transcript text...",
    )


@pytest.fixture
def exporter(tmp_path):
    return Exporter(output_dir=tmp_path)


class TestMarkdownExport:
    """Tests for Markdown export."""

    def test_export_markdown_creates_file(self, exporter, sample_summary, tmp_path):
        filepath = exporter.to_markdown(sample_summary)
        assert filepath.exists()
        assert filepath.suffix == ".md"

    def test_markdown_contains_title(self, exporter, sample_summary):
        filepath = exporter.to_markdown(sample_summary)
        content = filepath.read_text(encoding="utf-8")
        assert "Weekly Product Sync" in content

    def test_markdown_contains_summary(self, exporter, sample_summary):
        filepath = exporter.to_markdown(sample_summary)
        content = filepath.read_text(encoding="utf-8")
        assert "Q2 roadmap" in content

    def test_markdown_contains_action_items(self, exporter, sample_summary):
        filepath = exporter.to_markdown(sample_summary)
        content = filepath.read_text(encoding="utf-8")
        assert "Action Items" in content
        assert "James" in content
        assert "Maria" in content
        assert "Stripe" in content

    def test_markdown_contains_decisions(self, exporter, sample_summary):
        filepath = exporter.to_markdown(sample_summary)
        content = filepath.read_text(encoding="utf-8")
        assert "Key Decisions" in content
        assert "Prioritize Stripe" in content

    def test_markdown_contains_speakers(self, exporter, sample_summary):
        filepath = exporter.to_markdown(sample_summary)
        content = filepath.read_text(encoding="utf-8")
        assert "Speaker Contributions" in content
        assert "Sarah" in content

    def test_markdown_priority_emojis(self, exporter, sample_summary):
        filepath = exporter.to_markdown(sample_summary)
        content = filepath.read_text(encoding="utf-8")
        assert "🔴" in content  # HIGH
        assert "🟡" in content  # MEDIUM
        assert "🟢" in content  # LOW

    def test_markdown_high_priority_section(self, exporter, sample_summary):
        filepath = exporter.to_markdown(sample_summary)
        content = filepath.read_text(encoding="utf-8")
        assert "High Priority" in content


class TestJsonExport:
    """Tests for JSON export."""

    def test_export_json_creates_file(self, exporter, sample_summary, tmp_path):
        filepath = exporter.to_json(sample_summary)
        assert filepath.exists()
        assert filepath.suffix == ".json"

    def test_json_is_valid(self, exporter, sample_summary):
        filepath = exporter.to_json(sample_summary)
        content = filepath.read_text(encoding="utf-8")
        data = json.loads(content)
        assert isinstance(data, dict)

    def test_json_contains_metadata(self, exporter, sample_summary):
        filepath = exporter.to_json(sample_summary)
        data = json.loads(filepath.read_text(encoding="utf-8"))
        assert "metadata" in data
        assert data["metadata"]["title"] == "Weekly Product Sync"

    def test_json_contains_action_items(self, exporter, sample_summary):
        filepath = exporter.to_json(sample_summary)
        data = json.loads(filepath.read_text(encoding="utf-8"))
        assert "action_items" in data
        assert len(data["action_items"]) == 3

    def test_json_excludes_raw_transcript(self, exporter, sample_summary):
        filepath = exporter.to_json(sample_summary)
        data = json.loads(filepath.read_text(encoding="utf-8"))
        assert "raw_transcript" not in data

    def test_json_action_item_structure(self, exporter, sample_summary):
        filepath = exporter.to_json(sample_summary)
        data = json.loads(filepath.read_text(encoding="utf-8"))
        action = data["action_items"][0]
        assert "task" in action
        assert "owner" in action
        assert "priority" in action


class TestExportFormat:
    """Tests for the export dispatch method."""

    def test_export_markdown(self, exporter, sample_summary):
        path = exporter.export(sample_summary, fmt="markdown")
        assert path.suffix == ".md"

    def test_export_json(self, exporter, sample_summary):
        path = exporter.export(sample_summary, fmt="json")
        assert path.suffix == ".json"

    def test_export_unsupported_format(self, exporter, sample_summary):
        with pytest.raises(ValueError, match="Unsupported"):
            exporter.export(sample_summary, fmt="csv")

    def test_export_all(self, exporter, sample_summary, tmp_path):
        path = exporter.export(sample_summary, fmt="all")
        # Returns output directory
        assert path.is_dir()
        # Should have at least MD and JSON
        files = list(path.iterdir())
        extensions = {f.suffix for f in files}
        assert ".md" in extensions
        assert ".json" in extensions


class TestFilenameGeneration:
    """Tests for filename generation."""

    def test_filename_format(self, sample_summary):
        filename = Exporter._generate_filename(sample_summary, ".md")
        assert filename.startswith("meeting_")
        assert filename.endswith(".md")
        assert "20250414" in filename

    def test_filename_sanitization(self):
        summary = MeetingSummary(
            metadata=MeetingMetadata(title="Meeting: Q2 Review & Planning!"),
        )
        filename = Exporter._generate_filename(summary, ".json")
        assert "&" not in filename
        assert "!" not in filename
        assert ":" not in filename
