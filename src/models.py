"""
Pydantic data models for meeting notes, summaries, and action items.
"""

from __future__ import annotations

from datetime import datetime, date
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class Priority(str, Enum):
    """Action item priority levels."""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ActionItem(BaseModel):
    """Represents a single extracted action item from a meeting."""
    id: int = Field(..., description="Sequential action item ID")
    task: str = Field(..., description="Description of the action item")
    owner: str = Field(..., description="Person responsible for the task")
    due_date: Optional[str] = Field(None, description="Due date if mentioned (YYYY-MM-DD)")
    priority: Priority = Field(Priority.MEDIUM, description="Priority level")
    context: str = Field("", description="Original quote or context from transcript")

    def __str__(self) -> str:
        due = f" | Due: {self.due_date}" if self.due_date else ""
        return f"[{self.priority.value.upper()}] {self.task} → {self.owner}{due}"


class Speaker(BaseModel):
    """Represents a meeting participant identified from transcript."""
    name: str
    talk_time_pct: Optional[float] = Field(None, description="Percentage of speaking time")
    key_points: list[str] = Field(default_factory=list)


class KeyDecision(BaseModel):
    """A key decision made during the meeting."""
    decision: str
    made_by: str = ""
    context: str = ""


class MeetingMetadata(BaseModel):
    """Metadata about the meeting."""
    title: str = Field("Untitled Meeting", description="Meeting title")
    date: str = Field(
        default_factory=lambda: date.today().isoformat(),
        description="Meeting date"
    )
    duration_minutes: Optional[int] = Field(None, description="Duration in minutes")
    participants: list[str] = Field(default_factory=list)
    source_file: str = Field("", description="Original source file name")
    source_type: str = Field("transcript", description="transcript | audio")


class MeetingSummary(BaseModel):
    """Complete processed meeting output including summary, actions, and decisions."""
    metadata: MeetingMetadata = Field(default_factory=MeetingMetadata)
    executive_summary: str = Field("", description="High-level meeting summary")
    detailed_summary: str = Field("", description="Detailed section-by-section summary")
    key_topics: list[str] = Field(default_factory=list, description="Main topics discussed")
    key_decisions: list[KeyDecision] = Field(default_factory=list)
    action_items: list[ActionItem] = Field(default_factory=list)
    speakers: list[Speaker] = Field(default_factory=list)
    sentiment: str = Field("neutral", description="Overall meeting sentiment")
    raw_transcript: str = Field("", description="Original transcript text")
    processed_at: str = Field(
        default_factory=lambda: datetime.now().isoformat(),
        description="Processing timestamp"
    )

    @property
    def action_count(self) -> int:
        return len(self.action_items)

    @property
    def high_priority_actions(self) -> list[ActionItem]:
        return [a for a in self.action_items if a.priority == Priority.HIGH]
