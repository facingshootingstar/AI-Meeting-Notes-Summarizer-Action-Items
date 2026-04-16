"""
Action items extraction engine.
Uses OpenAI GPT-4o to identify tasks, assignees, priorities, and deadlines
from meeting transcripts.
"""

from __future__ import annotations

import json
import logging
from textwrap import dedent

from openai import OpenAI

from config.settings import (
    OPENAI_API_KEY,
    OPENAI_MODEL,
    OPENAI_MAX_TOKENS,
    OPENAI_TEMPERATURE,
)
from src.models import ActionItem, Priority

logger = logging.getLogger(__name__)


class ActionExtractor:
    """Extracts structured action items from meeting transcripts."""

    def __init__(self, api_key: str | None = None, model: str | None = None):
        self.api_key = api_key or OPENAI_API_KEY
        self.model = model or OPENAI_MODEL

        if not self.api_key:
            raise ValueError(
                "OpenAI API key is required. Set OPENAI_API_KEY in your .env file."
            )

        self.client = OpenAI(api_key=self.api_key)

    def extract(
        self,
        transcript: str,
        participants: list[str] | None = None,
    ) -> list[ActionItem]:
        """
        Extract action items from a meeting transcript.

        Args:
            transcript: Full meeting transcript text.
            participants: Known participant names to improve owner detection.

        Returns:
            List of ActionItem objects.
        """
        if not transcript.strip():
            logger.warning("Empty transcript provided — no action items to extract.")
            return []

        participant_note = ""
        if participants:
            participant_note = (
                f"\nKnown meeting participants: {', '.join(participants)}. "
                "Assign owners only from this list when possible."
            )

        system_prompt = dedent(f"""\
            You are a professional meeting analyst specializing in action item
            extraction. Analyze the meeting transcript and identify ALL action
            items — explicit or implied.
            {participant_note}

            Return your response as a valid JSON object with this structure:
            {{
                "action_items": [
                    {{
                        "id": 1,
                        "task": "Clear description of what needs to be done",
                        "owner": "Person responsible (use 'Unassigned' if unclear)",
                        "due_date": "YYYY-MM-DD or null if not mentioned",
                        "priority": "high | medium | low",
                        "context": "Relevant quote from transcript"
                    }}
                ]
            }}

            Priority guidelines:
            - HIGH: Blocking issues, urgent deadlines, client-facing tasks,
                    items with words like "ASAP", "critical", "urgent", "blocker"
            - MEDIUM: Standard follow-ups, regular deliverables, tasks with
                      reasonable timelines
            - LOW: Nice-to-haves, research tasks, "when you get a chance" items

            Rules:
            - Extract EVERY actionable commitment, even subtle ones
            - "I'll look into that" = action item
            - "Let's schedule a follow-up" = action item
            - "Can someone check on X?" = action item (owner = Unassigned)
            - Include the original context/quote for traceability
            - Be specific in task descriptions — avoid vague language
            - Assign owners based on who volunteered or was assigned
        """)

        logger.info("Extracting action items via OpenAI...")

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": transcript},
            ],
            max_tokens=OPENAI_MAX_TOKENS,
            temperature=OPENAI_TEMPERATURE,
            response_format={"type": "json_object"},
        )

        content = response.choices[0].message.content
        return self._parse_response(content)

    def _parse_response(self, response: str) -> list[ActionItem]:
        """Parse API response into ActionItem objects."""
        try:
            data = json.loads(response)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse action items JSON: {e}")
            return []

        raw_items = data.get("action_items", [])
        action_items = []

        for i, item in enumerate(raw_items, 1):
            try:
                action = ActionItem(
                    id=item.get("id", i),
                    task=item.get("task", ""),
                    owner=item.get("owner", "Unassigned"),
                    due_date=item.get("due_date"),
                    priority=self._parse_priority(item.get("priority", "medium")),
                    context=item.get("context", ""),
                )
                action_items.append(action)
            except Exception as e:
                logger.warning(f"Skipping malformed action item {i}: {e}")

        logger.info(f"Extracted {len(action_items)} action items.")
        return action_items

    @staticmethod
    def _parse_priority(value: str) -> Priority:
        """Safely parse a priority string into a Priority enum."""
        mapping = {
            "high": Priority.HIGH,
            "medium": Priority.MEDIUM,
            "low": Priority.LOW,
            "critical": Priority.HIGH,
            "urgent": Priority.HIGH,
            "normal": Priority.MEDIUM,
        }
        return mapping.get(value.lower().strip(), Priority.MEDIUM)
