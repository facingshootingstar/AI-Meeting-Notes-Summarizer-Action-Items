"""
Application settings and configuration management.
Loads environment variables and provides centralized config access.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# ── Load .env ──────────────────────────────────────────────────────────
load_dotenv()

# ── Paths ──────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
TEMPLATES_DIR = BASE_DIR / "templates"

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# ── OpenAI Configuration ──────────────────────────────────────────────
OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o")
OPENAI_MAX_TOKENS: int = int(os.getenv("OPENAI_MAX_TOKENS", "4096"))
OPENAI_TEMPERATURE: float = float(os.getenv("OPENAI_TEMPERATURE", "0.3"))

# ── Whisper Configuration ─────────────────────────────────────────────
WHISPER_MODEL: str = os.getenv("WHISPER_MODEL", "base")  # tiny, base, small, medium, large
WHISPER_LANGUAGE: str = os.getenv("WHISPER_LANGUAGE", "en")

# ── Supported Formats ─────────────────────────────────────────────────
SUPPORTED_AUDIO_FORMATS: list[str] = [".mp3", ".wav", ".m4a", ".ogg", ".flac", ".webm", ".mp4"]
SUPPORTED_TRANSCRIPT_FORMATS: list[str] = [".txt", ".vtt", ".srt"]

# ── Summary Settings ──────────────────────────────────────────────────
MAX_CHUNK_TOKENS: int = int(os.getenv("MAX_CHUNK_TOKENS", "6000"))
SUMMARY_STYLE: str = os.getenv("SUMMARY_STYLE", "concise")  # concise | detailed | executive

# ── Export Settings ────────────────────────────────────────────────────
DEFAULT_EXPORT_FORMAT: str = os.getenv("DEFAULT_EXPORT_FORMAT", "markdown")  # markdown | json | pdf | all
PDF_ENGINE: str = os.getenv("PDF_ENGINE", "weasyprint")  # weasyprint | pdfkit

# ── Logging ────────────────────────────────────────────────────────────
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE: str = os.getenv("LOG_FILE", str(BASE_DIR / "logs" / "app.log"))
