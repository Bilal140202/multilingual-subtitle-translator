# Multilingual Subtitle Translator

Stable multilingual subtitle generation system using faster-whisper, optimized for mixed-language videos with automatic English translation.

## Features

- **Mixed-language video support** - Handles videos with multiple languages
- **Automatic English translation** - Translates any detected language to English subtitles
- **Better sync** - Adjusted timestamps for cleaner subtitle timing
- **Reduced hallucinations/repetition** - Optimized Whisper parameters
- **Name corrections** - Auto-fixes Babymonster member names (Rora, Ahyeon, Ruka, Chiquita, Rita, Asa)
- **Spelling corrections** - Fixes common transcription spelling mistakes
- **Google Drive integration** - Download videos directly from Drive links
- **Telegram delivery** - Send generated SRT files via Telegram bot

## Setup

```bash
pip install faster-whisper gdown requests
```

### Model Download

The system uses `faster-whisper-large-v3` (CTranslate2 format). Download from HuggingFace or ModelScope:

```python
from faster_whisper import WhisperModel
model = WhisperModel("large-v3", device="cpu", compute_type="int8")
```

Or from ModelScope (if HuggingFace is rate-limited):
```bash
# Download model files from ModelScope mirror
curl -L -o model.bin "https://modelscope.cn/models/pengzhendong/faster-whisper-large-v3/resolve/master/model.bin"
```

## Usage

### Command Line

```bash
# Basic usage - translate video to English SRT
python generate_subtitles.py /path/to/video.mp4

# From Google Drive link
python generate_subtitles.py "https://drive.google.com/file/d/FILE_ID/view"

# With Telegram delivery
python generate_subtitles.py video.mp4 --send-telegram --telegram-chat-id YOUR_CHAT_ID

# Transcribe in original language (no translation)
python generate_subtitles.py video.mp4 --task transcribe

# Disable name corrections
python generate_subtitles.py video.mp4 --no-name-fix
```

### Python API

```python
from generate_subtitles import generate_subtitles

result = generate_subtitles(
    input_video="video.mp4",
    output_srt="output.srt",
    model_path="/path/to/local/model",
    task="translate",
    fix_names=True,
    send_telegram=True,
    telegram_chat_id="123456789",
)
```

## Name Corrections

The system automatically fixes these Babymonster member names:

| Whisper Output | Corrected To |
|---------------|--------------|
| Lora, Lo-ra   | Rora         |
| Ahyeon, Ah-yeon | Ahyeon     |
| Ruka, Rooka   | Ruka         |
| Chiquita, Chikita | Chiquita |
| Rita          | Rita         |
| Asa           | Asa          |

## Configuration

Key Whisper parameters (optimized for quality):

- `beam_size=5` - Beam search width
- `best_of=5` - Number of candidates
- `vad_filter=True` - Voice activity detection
- `condition_on_previous_text=False` - Reduces repetition
- `temperature=0.0` - Deterministic output
- `repetition_penalty=1.2` - Prevents loops
- `compression_ratio_threshold=2.2` - Filters hallucinations

## Environment Variables

- `TELEGRAM_BOT_TOKEN` - Telegram bot token for SRT delivery
- `HF_TOKEN` - HuggingFace token for model download

## Project Structure

```
scripts/
  generate_subtitles.py  - Main subtitle generation script
  video_downloader.py    - Google Drive / URL video downloader
  name_fixes.py          - Babymonster name correction module
  telegram_bot.py        - Telegram bot integration
```
