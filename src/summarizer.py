"""
AI-powered meeting summarization engine.
Uses OpenAI GPT-4o to generate executive and detailed summaries,
extract key topics, decisions, and overall sentiment.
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
    MAX_CHUNK_TOKENS,
    SUMMARY_STYLE,
)

logger = logging.getLogger(__name__)


class Summarizer:
    """Generates meeting summaries from transcript text using OpenAI GPT-4o."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        style: str | None = None,
    ):
        self.api_key = api_key or OPENAI_API_KEY
        self.model = model or OPENAI_MODEL
        self.style = style or SUMMARY_STYLE

        if not self.api_key:
            raise ValueError(
                "OpenAI API key is required. Set OPENAI_API_KEY in your .env file."
            )

        self.client = OpenAI(api_key=self.api_key)

    def summarize(self, transcript: str, participants: list[str] | None = None) -> dict:
        """
        Summarize a meeting transcript.

        Args:
            transcript: Full meeting transcript text.
            participants: Optional list of known participant names.

        Returns:
            dict with keys:
                - executive_summary: Brief high-level summary
                - detailed_summary: Section-by-section breakdown
                - key_topics: List of main topics
                - key_decisions: List of {decision, made_by, context}
                - sentiment: Overall meeting tone
                - speakers: List of {name, key_points}
        """
        if not transcript.strip():
            raise ValueError("Transcript is empty. Nothing to summarize.")

        # Chunk long transcripts to stay within token limits
        chunks = self._chunk_text(transcript, MAX_CHUNK_TOKENS)

        if len(chunks) == 1:
            return self._summarize_single(chunks[0], participants)
        else:
            logger.info(f"Transcript split into {len(chunks)} chunks for processing")
            return self._summarize_chunked(chunks, participants)

    def _summarize_single(self, transcript: str, participants: list[str] | None) -> dict:
        """Summarize a single transcript chunk."""
        participant_note = ""
        if participants:
            participant_note = f"\nKnown participants: {', '.join(participants)}"

        style_instruction = {
            "concise": "Keep the executive summary under 150 words.",
            "detailed": "Provide a thorough executive summary (200-400 words).",
            "executive": "Write a C-suite executive brief (under 100 words, bullet points).",
        }.get(self.style, "Keep the executive summary under 150 words.")

        system_prompt = dedent(f"""\
            You are a professional meeting analyst. Analyze the following meeting
            transcript and produce a structured summary.
            {style_instruction}
            {participant_note}

            Return your response as a valid JSON object with this exact structure:
            {{
                "executive_summary": "High-level summary of the meeting",
                "detailed_summary": "Detailed section-by-section breakdown with headers",
                "key_topics": ["topic1", "topic2", ...],
                "key_decisions": [
                    {{"decision": "...", "made_by": "...", "context": "..."}}
                ],
                "sentiment": "positive | neutral | negative | mixed",
                "speakers": [
                    {{"name": "...", "key_points": ["point1", "point2"]}}
                ]
            }}

            Rules:
            - Be factual — only include information from the transcript
            - Identify all speakers and their contributions
            - Capture every decision explicitly or implicitly made
            - Detect the overall tone / sentiment of the meeting
            - Use professional, concise language
        """)

        response = self._call_api(system_prompt, transcript)
        return self._parse_json_response(response)

    def _summarize_chunked(self, chunks: list[str], participants: list[str] | None) -> dict:
        """Summarize multiple transcript chunks, then merge."""
        chunk_summaries = []

        for i, chunk in enumerate(chunks, 1):
            logger.info(f"Summarizing chunk {i}/{len(chunks)}...")
            summary = self._summarize_single(chunk, participants)
            chunk_summaries.append(summary)

        # Merge chunk summaries
        return self._merge_summaries(chunk_summaries)

    def _merge_summaries(self, summaries: list[dict]) -> dict:
        """Merge multiple chunk summaries into a single coherent summary."""
        combined_text = json.dumps(summaries, indent=2)

        system_prompt = dedent("""\
            You are given multiple partial meeting summaries from different
            sections of the same meeting. Merge them into a single coherent
            summary.

            Return your response as a valid JSON object with this exact structure:
            {
                "executive_summary": "Unified high-level summary",
                "detailed_summary": "Merged detailed breakdown",
                "key_topics": ["topic1", "topic2", ...],
                "key_decisions": [
                    {"decision": "...", "made_by": "...", "context": "..."}
                ],
                "sentiment": "positive | neutral | negative | mixed",
                "speakers": [
                    {"name": "...", "key_points": ["point1", "point2"]}
                ]
            }

            Rules:
            - Deduplicate topics and decisions
            - Maintain chronological order where possible
            - Combine speaker points across chunks
        """)

        response = self._call_api(system_prompt, combined_text)
        return self._parse_json_response(response)

    def _call_api(self, system_prompt: str, user_content: str) -> str:
        """Make a call to the OpenAI API."""
        logger.debug(f"Calling OpenAI API ({self.model})...")

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
            max_tokens=OPENAI_MAX_TOKENS,
            temperature=OPENAI_TEMPERATURE,
            response_format={"type": "json_object"},
        )

        content = response.choices[0].message.content
        logger.debug("API response received.")
        return content

    @staticmethod
    def _parse_json_response(response: str) -> dict:
        """Parse and validate JSON response from API."""
        try:
            data = json.loads(response)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse API response as JSON: {e}")
            # Attempt to extract JSON from markdown code blocks
            import re
            match = re.search(r"```json\s*(.*?)\s*```", response, re.DOTALL)
            if match:
                data = json.loads(match.group(1))
            else:
                raise ValueError(f"API returned invalid JSON: {response[:200]}")

        # Ensure all expected keys exist
        defaults = {
            "executive_summary": "",
            "detailed_summary": "",
            "key_topics": [],
            "key_decisions": [],
            "sentiment": "neutral",
            "speakers": [],
        }
        for key, default in defaults.items():
            data.setdefault(key, default)

        return data

    @staticmethod
    def _chunk_text(text: str, max_tokens: int) -> list[str]:
        """
        Split text into chunks that fit within token limits.
        Approximation: 1 token ≈ 4 characters.
        """
        max_chars = max_tokens * 4
        if len(text) <= max_chars:
            return [text]

        chunks = []
        lines = text.split("\n")
        current_chunk = []
        current_len = 0

        for line in lines:
            line_len = len(line) + 1  # +1 for newline
            if current_len + line_len > max_chars and current_chunk:
                chunks.append("\n".join(current_chunk))
                current_chunk = []
                current_len = 0
            current_chunk.append(line)
            current_len += line_len

        if current_chunk:
            chunks.append("\n".join(current_chunk))

        return chunks
