"""
AI Meeting Notes Summarizer & Action Items Extractor
=====================================================
Main CLI application entry point.

Processes Zoom/Teams meeting transcripts or audio files to generate
structured summaries, extract action items, and assign owners.

Usage:
    python main.py --input data/sample_transcript.txt
    python main.py --input recording.mp3 --format all
    python main.py --input meeting.vtt --title "Sprint Planning" --format pdf
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from rich.console import Console
from rich.logging import RichHandler
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from config.settings import (
    BASE_DIR,
    DEFAULT_EXPORT_FORMAT,
    LOG_LEVEL,
    LOG_FILE,
    SUPPORTED_AUDIO_FORMATS,
    SUPPORTED_TRANSCRIPT_FORMATS,
    SUMMARY_STYLE,
)
from src.models import MeetingSummary, MeetingMetadata, Speaker, KeyDecision
from src.parser import TranscriptParser
from src.summarizer import Summarizer
from src.action_extractor import ActionExtractor
from src.exporter import Exporter

console = Console()

# ── Logging Setup ──────────────────────────────────────────────────────

def setup_logging(level: str = LOG_LEVEL) -> None:
    """Configure logging with Rich handler for pretty console output."""
    log_dir = Path(LOG_FILE).parent
    log_dir.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(message)s",
        datefmt="[%X]",
        handlers=[
            RichHandler(console=console, show_path=False, markup=True),
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
        ],
    )


# ── CLI Arguments ──────────────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        prog="ai-meeting-summarizer",
        description="🎙️ AI Meeting Notes Summarizer & Action Items Extractor",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
Examples:
  python main.py --input data/sample_transcript.txt
  python main.py --input recording.mp3 --format all
  python main.py --input meeting.vtt --title "Sprint Planning" --style executive
  python main.py --input notes.txt --output ./reports --format pdf
        """,
    )

    parser.add_argument(
        "-i", "--input",
        required=True,
        help="Path to meeting transcript (.txt, .vtt, .srt) or audio file (.mp3, .wav, etc.)",
    )
    parser.add_argument(
        "-o", "--output",
        default=None,
        help="Output directory (default: ./output)",
    )
    parser.add_argument(
        "-f", "--format",
        default=DEFAULT_EXPORT_FORMAT,
        choices=["markdown", "json", "pdf", "all"],
        help=f"Export format (default: {DEFAULT_EXPORT_FORMAT})",
    )
    parser.add_argument(
        "-t", "--title",
        default=None,
        help="Meeting title (auto-detected if not provided)",
    )
    parser.add_argument(
        "-s", "--style",
        default=SUMMARY_STYLE,
        choices=["concise", "detailed", "executive"],
        help=f"Summary style (default: {SUMMARY_STYLE})",
    )
    parser.add_argument(
        "--participants",
        nargs="*",
        default=None,
        help="List of known participant names",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose/debug logging",
    )

    return parser.parse_args()


# ── Core Pipeline ──────────────────────────────────────────────────────

def process_meeting(
    input_path: Path,
    title: str | None = None,
    style: str = "concise",
    participants: list[str] | None = None,
    export_format: str = "markdown",
    output_dir: Path | None = None,
) -> MeetingSummary:
    """
    Full meeting processing pipeline:
    1. Transcribe audio (if audio file) or parse transcript
    2. Summarize with AI
    3. Extract action items
    4. Build structured MeetingSummary
    5. Export to requested format

    Returns:
        MeetingSummary object with all data populated.
    """
    logger = logging.getLogger(__name__)

    # ── Step 1: Get transcript text ────────────────────────────────
    suffix = input_path.suffix.lower()
    transcript_text = ""
    detected_speakers = []

    if suffix in SUPPORTED_AUDIO_FORMATS:
        console.print("\n[bold cyan]🎙️  Transcribing audio...[/]")
        from src.transcriber import Transcriber
        transcriber = Transcriber()
        result = transcriber.transcribe(input_path)
        transcript_text = result["text"]
        console.print(
            f"[green]✓[/] Transcription complete: "
            f"{result['duration']:.0f}s audio → {len(transcript_text)} chars"
        )

    elif suffix in SUPPORTED_TRANSCRIPT_FORMATS:
        console.print("\n[bold cyan]📄  Parsing transcript...[/]")
        parser = TranscriptParser()
        result = parser.parse(input_path)
        transcript_text = result["text"]
        detected_speakers = result["speakers"]
        console.print(
            f"[green]✓[/] Parsed {result['format'].upper()}: "
            f"{len(result['segments'])} segments, "
            f"{len(detected_speakers)} speakers detected"
        )
    else:
        console.print(f"[red]✗ Unsupported file format: {suffix}[/]")
        sys.exit(1)

    # Use detected speakers if no participants provided
    if not participants and detected_speakers:
        participants = detected_speakers

    # ── Step 2: Summarize ──────────────────────────────────────────
    console.print("\n[bold cyan]🤖  Generating AI summary...[/]")
    summarizer = Summarizer(style=style)
    summary_data = summarizer.summarize(transcript_text, participants)
    console.print("[green]✓[/] Summary generated successfully")

    # ── Step 3: Extract action items ───────────────────────────────
    console.print("\n[bold cyan]📋  Extracting action items...[/]")
    extractor = ActionExtractor()
    action_items = extractor.extract(transcript_text, participants)
    console.print(f"[green]✓[/] Extracted {len(action_items)} action items")

    # ── Step 4: Build MeetingSummary ───────────────────────────────
    # Parse speakers from summary data
    speakers = []
    for s in summary_data.get("speakers", []):
        if isinstance(s, dict):
            speakers.append(Speaker(
                name=s.get("name", "Unknown"),
                key_points=s.get("key_points", []),
            ))

    # Parse key decisions
    decisions = []
    for d in summary_data.get("key_decisions", []):
        if isinstance(d, dict):
            decisions.append(KeyDecision(
                decision=d.get("decision", ""),
                made_by=d.get("made_by", ""),
                context=d.get("context", ""),
            ))

    meeting_title = title or input_path.stem.replace("_", " ").title()

    meeting_summary = MeetingSummary(
        metadata=MeetingMetadata(
            title=meeting_title,
            participants=participants or [],
            source_file=input_path.name,
            source_type="audio" if suffix in SUPPORTED_AUDIO_FORMATS else "transcript",
        ),
        executive_summary=summary_data.get("executive_summary", ""),
        detailed_summary=summary_data.get("detailed_summary", ""),
        key_topics=summary_data.get("key_topics", []),
        key_decisions=decisions,
        action_items=action_items,
        speakers=speakers,
        sentiment=summary_data.get("sentiment", "neutral"),
        raw_transcript=transcript_text,
    )

    # ── Step 5: Export ─────────────────────────────────────────────
    console.print(f"\n[bold cyan]💾  Exporting ({export_format})...[/]")
    exporter = Exporter(output_dir=output_dir)
    export_path = exporter.export(meeting_summary, fmt=export_format)
    console.print(f"[green]✓[/] Exported to: [bold]{export_path}[/]")

    return meeting_summary


# ── Pretty Display ─────────────────────────────────────────────────────

def display_results(summary: MeetingSummary) -> None:
    """Display a beautiful summary in the terminal using Rich."""
    console.print()

    # ── Header ─────────────────────────────────────────────────────
    header = Panel(
        f"[bold white]{summary.metadata.title}[/]\n"
        f"[dim]Date: {summary.metadata.date} | "
        f"Participants: {', '.join(summary.metadata.participants) or 'N/A'} | "
        f"Sentiment: {summary.sentiment.capitalize()}[/]",
        title="📋 Meeting Summary",
        border_style="cyan",
        padding=(1, 2),
    )
    console.print(header)

    # ── Executive Summary ──────────────────────────────────────────
    console.print(
        Panel(
            summary.executive_summary,
            title="📝 Executive Summary",
            border_style="blue",
            padding=(1, 2),
        )
    )

    # ── Key Topics ─────────────────────────────────────────────────
    if summary.key_topics:
        topics_text = " • ".join(summary.key_topics)
        console.print(
            Panel(
                f"[cyan]{topics_text}[/]",
                title="🎯 Key Topics",
                border_style="cyan",
            )
        )

    # ── Key Decisions ──────────────────────────────────────────────
    if summary.key_decisions:
        dec_table = Table(title="✅ Key Decisions", show_lines=True)
        dec_table.add_column("#", style="dim", width=4)
        dec_table.add_column("Decision", style="white")
        dec_table.add_column("Made By", style="cyan")

        for i, dec in enumerate(summary.key_decisions, 1):
            dec_table.add_row(str(i), dec.decision, dec.made_by)

        console.print(dec_table)
        console.print()

    # ── Action Items ───────────────────────────────────────────────
    if summary.action_items:
        action_table = Table(title="🚀 Action Items", show_lines=True)
        action_table.add_column("#", style="dim", width=4)
        action_table.add_column("Task", style="white", min_width=30)
        action_table.add_column("Owner", style="cyan")
        action_table.add_column("Priority", justify="center")
        action_table.add_column("Due Date", style="yellow")

        priority_colors = {
            "high": "[bold red]🔴 HIGH[/]",
            "medium": "[yellow]🟡 MEDIUM[/]",
            "low": "[green]🟢 LOW[/]",
        }

        for action in summary.action_items:
            action_table.add_row(
                str(action.id),
                action.task,
                action.owner,
                priority_colors.get(action.priority.value, action.priority.value),
                action.due_date or "—",
            )

        console.print(action_table)

        # High priority callout
        high = summary.high_priority_actions
        if high:
            console.print()
            alert_text = "\n".join(
                f"  ⚠️  [bold]{a.task}[/] → [cyan]{a.owner}[/]" for a in high
            )
            console.print(
                Panel(
                    alert_text,
                    title="⚠️  High Priority Alerts",
                    border_style="red",
                )
            )

    # ── Stats ──────────────────────────────────────────────────────
    console.print()
    stats = (
        f"[bold]Total Action Items:[/] {summary.action_count}  |  "
        f"[bold red]High Priority:[/] {len(summary.high_priority_actions)}  |  "
        f"[bold]Speakers:[/] {len(summary.speakers)}  |  "
        f"[bold]Decisions:[/] {len(summary.key_decisions)}"
    )
    console.print(Panel(stats, title="📊 Statistics", border_style="green"))
    console.print()


# ── Main Entry Point ───────────────────────────────────────────────────

def main() -> None:
    """Main application entry point."""
    args = parse_args()

    # Setup logging
    log_level = "DEBUG" if args.verbose else LOG_LEVEL
    setup_logging(log_level)

    # Banner
    console.print()
    console.print(
        Panel(
            Text("AI Meeting Notes Summarizer", style="bold white", justify="center"),
            subtitle="Powered by GPT-4o + Whisper",
            border_style="bright_cyan",
            padding=(1, 4),
        )
    )

    # Validate input
    input_path = Path(args.input)
    if not input_path.exists():
        console.print(f"[red]✗ Input file not found: {input_path}[/]")
        sys.exit(1)

    output_dir = Path(args.output) if args.output else None

    try:
        summary = process_meeting(
            input_path=input_path,
            title=args.title,
            style=args.style,
            participants=args.participants,
            export_format=args.format,
            output_dir=output_dir,
        )

        display_results(summary)

        console.print("[bold green]✅ Processing complete![/]\n")

    except ValueError as e:
        console.print(f"\n[red]Configuration Error: {e}[/]")
        sys.exit(1)
    except KeyboardInterrupt:
        console.print("\n[yellow]⚠️  Processing interrupted by user.[/]")
        sys.exit(130)
    except Exception as e:
        logging.getLogger(__name__).exception("Unexpected error")
        console.print(f"\n[red]✗ Error: {e}[/]")
        sys.exit(1)


if __name__ == "__main__":
    main()
