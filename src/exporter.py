"""
Export engine for meeting summaries and action items.
Supports Markdown, JSON, and PDF output formats.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path

from config.settings import OUTPUT_DIR, TEMPLATES_DIR, PDF_ENGINE
from src.models import MeetingSummary

logger = logging.getLogger(__name__)


class Exporter:
    """Exports MeetingSummary to Markdown, JSON, or PDF."""

    def __init__(self, output_dir: str | Path | None = None):
        self.output_dir = Path(output_dir) if output_dir else OUTPUT_DIR
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def export(self, summary: MeetingSummary, fmt: str = "markdown") -> Path:
        """
        Export a meeting summary to the specified format.

        Args:
            summary: MeetingSummary object.
            fmt: Output format — 'markdown', 'json', 'pdf', or 'all'.

        Returns:
            Path to the exported file (or directory if 'all').
        """
        fmt = fmt.lower().strip()

        if fmt == "all":
            return self._export_all(summary)
        elif fmt == "markdown":
            return self.to_markdown(summary)
        elif fmt == "json":
            return self.to_json(summary)
        elif fmt == "pdf":
            return self.to_pdf(summary)
        else:
            raise ValueError(f"Unsupported export format: {fmt}")

    def _export_all(self, summary: MeetingSummary) -> Path:
        """Export to all supported formats."""
        self.to_markdown(summary)
        self.to_json(summary)
        try:
            self.to_pdf(summary)
        except Exception as e:
            logger.warning(f"PDF export skipped: {e}")
        return self.output_dir

    # ── Markdown Export ────────────────────────────────────────────────

    def to_markdown(self, summary: MeetingSummary) -> Path:
        """Export meeting summary as a clean Markdown document."""
        filename = self._generate_filename(summary, ".md")
        filepath = self.output_dir / filename

        lines = [
            f"# 📋 Meeting Summary: {summary.metadata.title}",
            "",
            f"**Date:** {summary.metadata.date}  ",
            f"**Participants:** {', '.join(summary.metadata.participants) or 'N/A'}  ",
        ]

        if summary.metadata.duration_minutes:
            lines.append(f"**Duration:** {summary.metadata.duration_minutes} minutes  ")

        lines.append(f"**Sentiment:** {summary.sentiment.capitalize()}  ")
        lines.append(f"**Processed:** {summary.processed_at}  ")
        lines.append("")

        # Executive summary
        lines.append("---")
        lines.append("")
        lines.append("## 📝 Executive Summary")
        lines.append("")
        lines.append(summary.executive_summary)
        lines.append("")

        # Key topics
        if summary.key_topics:
            lines.append("## 🎯 Key Topics")
            lines.append("")
            for topic in summary.key_topics:
                lines.append(f"- {topic}")
            lines.append("")

        # Detailed summary
        if summary.detailed_summary:
            lines.append("## 📖 Detailed Summary")
            lines.append("")
            lines.append(summary.detailed_summary)
            lines.append("")

        # Key decisions
        if summary.key_decisions:
            lines.append("## ✅ Key Decisions")
            lines.append("")
            lines.append("| # | Decision | Made By |")
            lines.append("|---|----------|---------|")
            for i, dec in enumerate(summary.key_decisions, 1):
                made_by = dec.made_by if isinstance(dec, dict) is False else dec.get("made_by", "")
                decision = dec.decision if isinstance(dec, dict) is False else dec.get("decision", "")
                if hasattr(dec, "made_by"):
                    lines.append(f"| {i} | {dec.decision} | {dec.made_by} |")
                else:
                    lines.append(f"| {i} | {dec.get('decision', '')} | {dec.get('made_by', '')} |")
            lines.append("")

        # Action items
        if summary.action_items:
            lines.append("## 🚀 Action Items")
            lines.append("")
            lines.append("| # | Task | Owner | Priority | Due Date |")
            lines.append("|---|------|-------|----------|----------|")
            for action in summary.action_items:
                priority_emoji = {
                    "high": "🔴",
                    "medium": "🟡",
                    "low": "🟢",
                }.get(action.priority.value, "⚪")
                due = action.due_date or "—"
                lines.append(
                    f"| {action.id} | {action.task} | {action.owner} "
                    f"| {priority_emoji} {action.priority.value.upper()} | {due} |"
                )
            lines.append("")

            # High priority callout
            high_priority = summary.high_priority_actions
            if high_priority:
                lines.append("### ⚠️ High Priority Items")
                lines.append("")
                for action in high_priority:
                    lines.append(f"- **{action.task}** → {action.owner}")
                    if action.context:
                        lines.append(f"  > _{action.context}_")
                lines.append("")

        # Speaker contributions
        if summary.speakers:
            lines.append("## 👥 Speaker Contributions")
            lines.append("")
            for speaker in summary.speakers:
                name = speaker.name if hasattr(speaker, "name") else speaker.get("name", "")
                lines.append(f"### {name}")
                key_points = (
                    speaker.key_points
                    if hasattr(speaker, "key_points")
                    else speaker.get("key_points", [])
                )
                for point in key_points:
                    lines.append(f"- {point}")
                lines.append("")

        lines.append("---")
        lines.append(f"*Generated by AI Meeting Notes Summarizer*")

        filepath.write_text("\n".join(lines), encoding="utf-8")
        logger.info(f"Markdown exported: {filepath}")
        return filepath

    # ── JSON Export ─────────────────────────────────────────────────────

    def to_json(self, summary: MeetingSummary) -> Path:
        """Export meeting summary as structured JSON."""
        filename = self._generate_filename(summary, ".json")
        filepath = self.output_dir / filename

        data = summary.model_dump(mode="json")
        # Remove raw transcript from JSON export to keep file size small
        data.pop("raw_transcript", None)

        filepath.write_text(
            json.dumps(data, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        logger.info(f"JSON exported: {filepath}")
        return filepath

    # ── PDF Export ──────────────────────────────────────────────────────

    def to_pdf(self, summary: MeetingSummary) -> Path:
        """Export meeting summary as a styled PDF report."""
        filename = self._generate_filename(summary, ".pdf")
        filepath = self.output_dir / filename

        # Generate HTML from template
        html_content = self._render_html(summary)

        if PDF_ENGINE == "weasyprint":
            return self._pdf_via_weasyprint(html_content, filepath)
        else:
            return self._pdf_via_pdfkit(html_content, filepath)

    def _render_html(self, summary: MeetingSummary) -> str:
        """Render meeting summary to HTML using Jinja2 template."""
        try:
            from jinja2 import Environment, FileSystemLoader
        except ImportError:
            raise ImportError("Jinja2 is required for PDF export: pip install jinja2")

        template_path = TEMPLATES_DIR / "report.html"
        if not template_path.exists():
            logger.warning("HTML template not found, using inline template.")
            return self._inline_html(summary)

        env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)))
        template = env.get_template("report.html")
        return template.render(summary=summary)

    def _inline_html(self, summary: MeetingSummary) -> str:
        """Fallback inline HTML template when the file template is missing."""
        actions_rows = ""
        for a in summary.action_items:
            due = a.due_date or "—"
            actions_rows += (
                f"<tr><td>{a.id}</td><td>{a.task}</td>"
                f"<td>{a.owner}</td><td>{a.priority.value.upper()}</td>"
                f"<td>{due}</td></tr>\n"
            )

        decisions_rows = ""
        for d in summary.key_decisions:
            if hasattr(d, "decision"):
                decisions_rows += f"<tr><td>{d.decision}</td><td>{d.made_by}</td></tr>\n"
            else:
                decisions_rows += (
                    f"<tr><td>{d.get('decision','')}</td>"
                    f"<td>{d.get('made_by','')}</td></tr>\n"
                )

        return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8">
<title>{summary.metadata.title}</title>
<style>
body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 40px; color: #1a1a2e; }}
h1 {{ color: #16213e; border-bottom: 3px solid #0f3460; padding-bottom: 10px; }}
h2 {{ color: #0f3460; margin-top: 30px; }}
table {{ border-collapse: collapse; width: 100%; margin: 15px 0; }}
th, td {{ border: 1px solid #ddd; padding: 10px; text-align: left; }}
th {{ background: #0f3460; color: white; }}
tr:nth-child(even) {{ background: #f8f9fa; }}
.meta {{ color: #555; font-size: 0.95em; }}
.highlight {{ background: #fff3cd; padding: 15px; border-left: 4px solid #ffc107; margin: 15px 0; }}
</style></head><body>
<h1>📋 {summary.metadata.title}</h1>
<p class="meta"><strong>Date:</strong> {summary.metadata.date} |
<strong>Participants:</strong> {', '.join(summary.metadata.participants) or 'N/A'} |
<strong>Sentiment:</strong> {summary.sentiment}</p>
<h2>📝 Executive Summary</h2><p>{summary.executive_summary}</p>
<h2>✅ Key Decisions</h2>
<table><tr><th>Decision</th><th>Made By</th></tr>{decisions_rows}</table>
<h2>🚀 Action Items</h2>
<table><tr><th>#</th><th>Task</th><th>Owner</th><th>Priority</th><th>Due</th></tr>
{actions_rows}</table>
<hr><p><em>Generated by AI Meeting Notes Summarizer</em></p>
</body></html>"""

    @staticmethod
    def _pdf_via_weasyprint(html: str, filepath: Path) -> Path:
        """Generate PDF using WeasyPrint."""
        try:
            from weasyprint import HTML
        except ImportError:
            raise ImportError(
                "WeasyPrint is required for PDF export: pip install weasyprint"
            )
        HTML(string=html).write_pdf(str(filepath))
        logger.info(f"PDF exported (weasyprint): {filepath}")
        return filepath

    @staticmethod
    def _pdf_via_pdfkit(html: str, filepath: Path) -> Path:
        """Generate PDF using pdfkit (wkhtmltopdf)."""
        try:
            import pdfkit
        except ImportError:
            raise ImportError(
                "pdfkit is required for PDF export: pip install pdfkit\n"
                "Also install wkhtmltopdf: https://wkhtmltopdf.org/downloads.html"
            )
        pdfkit.from_string(html, str(filepath))
        logger.info(f"PDF exported (pdfkit): {filepath}")
        return filepath

    # ── Helpers ─────────────────────────────────────────────────────────

    @staticmethod
    def _generate_filename(summary: MeetingSummary, extension: str) -> str:
        """Generate a clean filename from meeting metadata."""
        title = summary.metadata.title.lower()
        title = "".join(c if c.isalnum() or c == " " else "" for c in title)
        title = title.strip().replace(" ", "_")[:50]
        date_str = summary.metadata.date.replace("-", "")
        return f"meeting_{date_str}_{title}{extension}"
