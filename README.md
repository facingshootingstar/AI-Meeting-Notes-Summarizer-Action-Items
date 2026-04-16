# 🎙️ AI Meeting Notes Summarizer & Action Items Extractor

A production-ready Python tool that transforms Zoom/Teams meeting transcripts or audio recordings into structured summaries with automatically extracted action items, assigned owners, priority levels, and deadlines — powered by OpenAI GPT-4o and Whisper.

![Python](https://img.shields.io/badge/Python-3.11+-3776ab?style=for-the-badge&logo=python&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4o-412991?style=for-the-badge&logo=openai&logoColor=white)
![Whisper](https://img.shields.io/badge/Whisper-Audio_AI-ff6f00?style=for-the-badge)
![Pydantic](https://img.shields.io/badge/Pydantic-V2-e92063?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

---

## 📖 About

Meetings generate valuable decisions and commitments — but they're easily lost in long transcripts. This tool solves that by using AI to:

- **Summarize** entire meetings into executive-ready briefs
- **Extract** every action item (explicit and implied)
- **Assign** owners and detect deadlines automatically
- **Export** clean reports in Markdown, JSON, or styled PDF

It handles Zoom VTT exports, Teams SRT files, plain text transcripts, and raw audio files (MP3, WAV, M4A, etc.) through OpenAI Whisper transcription.

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🎙️ **Audio Transcription** | Convert MP3/WAV/M4A audio to text via OpenAI Whisper (local model) |
| 📄 **Multi-Format Parsing** | Parse Zoom VTT, SRT subtitles, and plain text transcripts |
| 🤖 **AI Summarization** | Generate executive, concise, or detailed summaries via GPT-4o |
| 📋 **Action Item Extraction** | Identify tasks, owners, deadlines, and priorities automatically |
| 👥 **Speaker Detection** | Recognize participants and their key contributions |
| ✅ **Decision Tracking** | Capture all key decisions made during the meeting |
| 📊 **Priority Classification** | Auto-classify actions as High / Medium / Low priority |
| 💾 **Multi-Format Export** | Export to Markdown, JSON, or professionally styled PDF |
| 🎨 **Rich CLI Interface** | Beautiful terminal output with tables, panels, and color coding |
| 📈 **Long Meeting Support** | Automatic chunking for transcripts exceeding token limits |

---

## 🏗️ Project Structure

```
AI-Meeting-Notes-Summarizer-Action-Items/
├── config/
│   ├── __init__.py
│   └── settings.py              # Centralized configuration
├── src/
│   ├── __init__.py
│   ├── models.py                # Pydantic V2 data models
│   ├── transcriber.py           # Whisper audio transcription
│   ├── parser.py                # VTT/SRT/TXT transcript parser
│   ├── summarizer.py            # GPT-4o summarization engine
│   ├── action_extractor.py      # Action items + owner extraction
│   └── exporter.py              # MD/JSON/PDF export engine
├── templates/
│   └── report.html              # Jinja2 PDF report template
├── data/
│   ├── sample_transcript.txt    # Sample meeting transcript
│   └── sample_transcript.vtt    # Sample Zoom VTT export
├── output/                      # Generated reports directory
├── tests/
│   ├── __init__.py
│   ├── test_parser.py
│   ├── test_summarizer.py
│   ├── test_action_extractor.py
│   └── test_exporter.py
├── main.py                      # CLI entry point
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## 🛠️ Tech Stack

| Technology | Version | Purpose |
|-----------|---------|---------|
| Python | 3.11+ | Core runtime |
| OpenAI API | 1.52+ | GPT-4o summarization & action extraction |
| OpenAI Whisper | Latest | Local audio-to-text transcription |
| Pydantic | 2.9+ | Data validation & structured models |
| Rich | 13.9+ | Beautiful terminal interface |
| Jinja2 | 3.1+ | PDF report templating |
| WeasyPrint | 62+ | HTML-to-PDF rendering |
| python-dotenv | 1.0+ | Environment configuration |
| pytest | 8.3+ | Testing framework |

---

## 🚀 Installation

### 1. Clone the Repository

```bash
git clone https://github.com/facingshootingstar/AI-Meeting-Notes-Summarizer-Action-Items.git
cd AI-Meeting-Notes-Summarizer-Action-Items
```

### 2. Create Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment

```bash
cp .env.example .env
# Edit .env and add your OpenAI API key
```

> **Note:** For audio transcription, Whisper requires `ffmpeg` installed on your system.
> Install via: `winget install ffmpeg` (Windows) or `brew install ffmpeg` (macOS)

---

## 📋 How to Use

### Process a Text Transcript

```bash
python main.py --input data/sample_transcript.txt
```

### Process a Zoom VTT Export

```bash
python main.py --input meeting_recording.vtt --title "Sprint Planning"
```

### Process an Audio Recording

```bash
python main.py --input meeting_audio.mp3 --format all
```

### Advanced Options

```bash
# Executive-style summary exported to PDF
python main.py --input transcript.txt --style executive --format pdf

# Specify participants and custom output directory
python main.py --input notes.txt --participants Sarah James Maria --output ./reports

# Export all formats (Markdown + JSON + PDF)
python main.py --input meeting.vtt --format all --title "Q2 Review"

# Verbose logging for debugging
python main.py --input data/sample_transcript.txt -v
```

### CLI Options

| Flag | Description | Default |
|------|-------------|---------|
| `-i, --input` | Path to transcript or audio file | *required* |
| `-o, --output` | Output directory | `./output` |
| `-f, --format` | Export format: `markdown`, `json`, `pdf`, `all` | `markdown` |
| `-t, --title` | Meeting title | Auto-detected |
| `-s, --style` | Summary style: `concise`, `detailed`, `executive` | `concise` |
| `--participants` | Known participant names | Auto-detected |
| `-v, --verbose` | Enable debug logging | `false` |

---

## 📊 Sample Output

### Terminal Output

The tool displays a rich, color-coded summary directly in the terminal:

```
┌──────────────────────────────────────────────────┐
│          AI Meeting Notes Summarizer             │
│           Powered by GPT-4o + Whisper            │
└──────────────────────────────────────────────────┘

📄 Parsing transcript...
✓ Parsed TXT: 35 segments, 3 speakers detected

🤖 Generating AI summary...
✓ Summary generated successfully

📋 Extracting action items...
✓ Extracted 7 action items

💾 Exporting (markdown)...
✓ Exported to: output/meeting_20250414_weekly_product_sync.md
```

### Action Items Table

```
┌─────────────────── 🚀 Action Items ───────────────────┐
│ #  │ Task                        │ Owner  │ Priority  │
│ 1  │ Share mockups in Figma      │ James  │ 🟡 MEDIUM │
│ 2  │ Set up staging environment  │ James  │ 🔴 HIGH   │
│ 3  │ Fix Stripe payment issues   │ Maria  │ 🔴 HIGH   │
│ 4  │ Review payment PRs          │ James  │ 🟡 MEDIUM │
│ 5  │ Create JIRA bug tickets     │ James  │ 🟢 LOW    │
│ 6  │ Prepare demo script         │ Maria  │ 🟡 MEDIUM │
└───────────────────────────────────────────────────────┘
```

---

## 🧪 Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage report
pytest tests/ -v --cov=src --cov-report=term-missing

# Run specific test module
pytest tests/test_parser.py -v
```

---

## 📁 Supported Input Formats

| Format | Extension | Source |
|--------|-----------|--------|
| WebVTT | `.vtt` | Zoom, Google Meet |
| SubRip | `.srt` | Teams, generic |
| Plain Text | `.txt` | Manual notes, any source |
| Audio | `.mp3, .wav, .m4a, .ogg, .flac, .webm, .mp4` | Any recording |

---

## ⚙️ Configuration

All settings are configurable via environment variables (`.env` file):

| Variable | Description | Default |
|----------|-------------|---------|
| `OPENAI_API_KEY` | Your OpenAI API key | *required* |
| `OPENAI_MODEL` | Model for summarization | `gpt-4o` |
| `WHISPER_MODEL` | Whisper model size | `base` |
| `SUMMARY_STYLE` | Default summary style | `concise` |
| `DEFAULT_EXPORT_FORMAT` | Default output format | `markdown` |
| `PDF_ENGINE` | PDF engine choice | `weasyprint` |

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/new-feature`)
3. Commit your changes (`git commit -m 'Add new feature'`)
4. Push to the branch (`git push origin feature/new-feature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- [OpenAI](https://openai.com/) — GPT-4o and Whisper models
- [Rich](https://github.com/Textualize/rich) — Beautiful terminal formatting
- [Pydantic](https://docs.pydantic.dev/) — Data validation framework
- [WeasyPrint](https://weasyprint.org/) — PDF generation engine
