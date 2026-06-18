#!/usr/bin/env python3
"""
Stable Multilingual Subtitle Translator
Adapted from Colab notebook for local use.

Features:
- Mixed-language video support
- Better sync with adjusted timestamps
- Reduced hallucinations/repetition
- Automatic English translation
- Google Drive video download support
- Babymonster member name corrections
- Spelling mistake auto-fix
- Telegram bot integration for SRT delivery
"""

import os
import sys
import datetime
import argparse
import subprocess
import re
import json
import requests

# =========================
# CONFIGURATION
# =========================
DEFAULT_MODEL_SIZE = "large-v3"
DEFAULT_MODEL_PATH = "/home/z/.cache/huggingface/hub/models--Systran--faster-whisper-large-v3/snapshots/main"
DEFAULT_BEAM_SIZE = 5
DEFAULT_BEST_OF = 5
DEFAULT_VAD_FILTER = True
DEFAULT_WORD_TIMESTAMPS = True
DEFAULT_CONDITION_ON_PREVIOUS_TEXT = False
DEFAULT_TEMPERATURE = 0.0
DEFAULT_COMPRESSION_RATIO_THRESHOLD = 2.2
DEFAULT_LOG_PROB_THRESHOLD = -1.0
DEFAULT_NO_SPEECH_THRESHOLD = 0.6
DEFAULT_REPETITION_PENALTY = 1.2

# Timestamp adjustment offsets (from Colab notebook)
START_OFFSET = -0.10
END_OFFSET = -0.03
MIN_SEGMENT_DURATION = 0.1

# Telegram bot config
TELEGRAM_BOT_TOKEN = "8980383022:AAG551IQm3CwkUQC6JbuVvKQehJPnRgzTxA"
TELEGRAM_API_BASE = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"

# =========================
# NAME CORRECTIONS
# =========================
# Babymonster member name fixes (case-insensitive matching)
NAME_CORRECTIONS = {
    # Common whisper misrecognitions -> Correct spellings
    "lora": "Rora",
    "rora": "Rora",
    "roora": "Rora",
    "lo-ra": "Rora",
    "ahyeon": "Ahyeon",
    "ah-yeon": "Ahyeon",
    "a-hyeon": "Ahyeon",
    "ah yeon": "Ahyeon",
    "ruka": "Ruka",
    "ru-ka": "Ruka",
    "rooka": "Ruka",
    "chiquita": "Chiquita",
    "chikita": "Chiquita",
    "chiquitta": "Chiquita",
    "rita": "Rita",
    "asa": "Asa",
    "asa ": "Asa ",
    # Additional common misrecognitions
    "baby monster": "Babymonster",
    "baby monsters": "Babymonster",
    "babymonster": "Babymonster",
    "ygs": "YG",
    "yg's": "YG's",
    "y g": "YG",
}

# General spelling corrections for common English/Korean transcription errors
SPELLING_CORRECTIONS = {
    "subsribe": "subscribe",
    "subcribe": "subscribe",
    "subscribtion": "subscription",
    "recieve": "receive",
    "definately": "definitely",
    "seperate": "separate",
    "occured": "occurred",
    "untill": "until",
    "becuase": "because",
    "thier": "their",
    "realy": "really",
    "freind": "friend",
    "beautful": "beautiful",
    "beautfiul": "beautiful",
    "korean": "Korean",
    "japan": "Japan",
    "k-pop": "K-pop",
    "kpop": "K-pop",
}


def fix_names_and_spelling(text: str) -> str:
    """Apply name corrections and spelling fixes to subtitle text."""
    original = text

    # First, apply name corrections (case-insensitive word matching)
    for wrong, correct in NAME_CORRECTIONS.items():
        # Use word boundary matching for names
        pattern = r'\b' + re.escape(wrong) + r'\b'
        text = re.sub(pattern, correct, text, flags=re.IGNORECASE)

    # Then apply spelling corrections
    for wrong, correct in SPELLING_CORRECTIONS.items():
        pattern = r'\b' + re.escape(wrong) + r'\b'
        text = re.sub(pattern, correct, text, flags=re.IGNORECASE)

    return text


def format_timestamp(seconds: float) -> str:
    """Convert seconds to SRT timestamp format HH:MM:SS,mmm"""
    td = datetime.timedelta(seconds=seconds)
    total_seconds = int(td.total_seconds())
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    milliseconds = int(td.microseconds / 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02},{milliseconds:03}"


def send_telegram_message(chat_id: str, text: str) -> bool:
    """Send a text message via Telegram bot."""
    url = f"{TELEGRAM_API_BASE}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML"
    }
    try:
        resp = requests.post(url, json=payload, timeout=30)
        if resp.status_code == 200:
            print(f"  Telegram message sent to {chat_id}")
            return True
        else:
            print(f"  Telegram error: {resp.status_code} - {resp.text[:200]}")
            return False
    except Exception as e:
        print(f"  Telegram send failed: {e}")
        return False


def send_telegram_document(chat_id: str, file_path: str, caption: str = "") -> bool:
    """Send a file document via Telegram bot."""
    url = f"{TELEGRAM_API_BASE}/sendDocument"
    try:
        with open(file_path, "rb") as f:
            files = {"document": (os.path.basename(file_path), f)}
            data = {"chat_id": chat_id}
            if caption:
                data["caption"] = caption
            resp = requests.post(url, data=data, files=files, timeout=120)
            if resp.status_code == 200:
                print(f"  Telegram file sent: {os.path.basename(file_path)}")
                return True
            else:
                print(f"  Telegram error: {resp.status_code} - {resp.text[:200]}")
                return False
    except Exception as e:
        print(f"  Telegram file send failed: {e}")
        return False


def get_telegram_chat_id() -> str:
    """Get the chat ID for the bot by checking recent updates."""
    url = f"{TELEGRAM_API_BASE}/getUpdates"
    try:
        resp = requests.get(url, timeout=10)
        data = resp.json()
        if data.get("ok") and data.get("result"):
            # Get the most recent chat ID
            for update in reversed(data["result"]):
                if "message" in update:
                    return str(update["message"]["chat"]["id"])
                if "callback_query" in update:
                    return str(update["callback_query"]["from"]["id"])
    except Exception as e:
        print(f"  Could not get chat ID: {e}")
    return None


def download_from_drive(url: str, output_dir: str = "/home/z/my-project/download") -> str:
    """Download a video from Google Drive using gdown."""
    import gdown

    os.makedirs(output_dir, exist_ok=True)

    # Handle different Google Drive URL formats
    file_id = None
    if "/file/d/" in url:
        match = re.search(r"/file/d/([a-zA-Z0-9_-]+)", url)
        if match:
            file_id = match.group(1)
    elif "open?id=" in url:
        match = re.search(r"open\?id=([a-zA-Z0-9_-]+)", url)
        if match:
            file_id = match.group(1)
    elif "?id=" in url:
        match = re.search(r"\?id=([a-zA-Z0-9_-]+)", url)
        if match:
            file_id = match.group(1)

    if file_id:
        drive_url = f"https://drive.google.com/uc?id={file_id}"
        output_path = os.path.join(output_dir, f"{file_id}.mp4")
        print(f"Downloading from Google Drive (ID: {file_id})...")
        gdown.download(drive_url, output_path, quiet=False, fuzzy=True)
        return output_path
    else:
        print(f"Attempting fuzzy download from: {url}")
        output_path = os.path.join(output_dir, "downloaded_video.mp4")
        gdown.download(url, output_path, quiet=False, fuzzy=True)
        return output_path


def download_video(url: str, output_dir: str = "/home/z/my-project/download") -> str:
    """Download a video from a URL. Supports Google Drive links."""
    os.makedirs(output_dir, exist_ok=True)

    if "drive.google.com" in url:
        return download_from_drive(url, output_dir)

    # For direct URLs, use wget/curl
    filename = url.split("/")[-1].split("?")[0]
    if not filename.endswith((".mp4", ".mkv", ".avi", ".mov", ".webm", ".flv")):
        filename = "downloaded_video.mp4"

    output_path = os.path.join(output_dir, filename)
    print(f"Downloading video from: {url}")
    subprocess.run(["wget", "-q", "--show-progress", "-O", output_path, url], check=True)
    return output_path


def generate_subtitles(
    input_video: str,
    output_srt: str = None,
    model_size: str = DEFAULT_MODEL_SIZE,
    model_path: str = None,
    task: str = "translate",
    language: str = None,
    beam_size: int = DEFAULT_BEAM_SIZE,
    best_of: int = DEFAULT_BEST_OF,
    vad_filter: bool = DEFAULT_VAD_FILTER,
    word_timestamps: bool = DEFAULT_WORD_TIMESTAMPS,
    condition_on_previous_text: bool = DEFAULT_CONDITION_ON_PREVIOUS_TEXT,
    temperature: float = DEFAULT_TEMPERATURE,
    compression_ratio_threshold: float = DEFAULT_COMPRESSION_RATIO_THRESHOLD,
    log_prob_threshold: float = DEFAULT_LOG_PROB_THRESHOLD,
    no_speech_threshold: float = DEFAULT_NO_SPEECH_THRESHOLD,
    repetition_penalty: float = DEFAULT_REPETITION_PENALTY,
    fix_names: bool = True,
    send_telegram: bool = False,
    telegram_chat_id: str = None,
):
    """Generate subtitles from a video file using faster-whisper."""

    if input_video.lower().endswith(".srt"):
        print("Error: Please choose a video file, not an SRT file.")
        return None

    if not os.path.exists(input_video):
        print(f"Error: File not found: {input_video}")
        return None

    if output_srt is None:
        output_srt = input_video.rsplit(".", 1)[0] + ".srt"

    # Detect device and compute type
    try:
        import torch
        device = "cuda" if torch.cuda.is_available() else "cpu"
        compute_type = "float16" if device == "cuda" else "int8"
    except ImportError:
        device = "cpu"
        compute_type = "int8"

    print(f"Using device: {device}")
    print(f"Compute type: {compute_type}")
    print(f"Model: {model_size}")
    print(f"Task: {task}")
    print(f"Name corrections: {'ON' if fix_names else 'OFF'}")

    if device == "cpu":
        print("\nNote: Running on CPU. Large-v3 on CPU takes ~10-30x real-time.\n")

    from faster_whisper import WhisperModel

    # Use local model path if available, otherwise download
    if model_path and os.path.exists(model_path):
        print(f"Loading model from local cache: {model_path}")
        model = WhisperModel(model_path, device=device, compute_type=compute_type)
    else:
        print(f"Loading model: {model_size}...")
        model = WhisperModel(model_size, device=device, compute_type=compute_type)

    task_label = "Translating to English" if task == "translate" else "Transcribing"
    print(f"{task_label}...")

    transcribe_kwargs = {
        "beam_size": beam_size,
        "best_of": best_of,
        "vad_filter": vad_filter,
        "word_timestamps": word_timestamps,
        "condition_on_previous_text": condition_on_previous_text,
        "temperature": temperature,
        "compression_ratio_threshold": compression_ratio_threshold,
        "log_prob_threshold": log_prob_threshold,
        "no_speech_threshold": no_speech_threshold,
        "repetition_penalty": repetition_penalty,
    }

    if language:
        transcribe_kwargs["language"] = language

    segments, info = model.transcribe(input_video, task=task, **transcribe_kwargs)

    print(f"Detected language: {info.language} ({info.language_probability:.2f})")
    print(f"Duration: {info.duration:.1f}s")
    print(f"Saving subtitles to: {output_srt}")

    corrections_made = 0
    subtitle_count = 0
    with open(output_srt, "w", encoding="utf-8") as f:
        for segment in segments:
            # Apply timestamp adjustments from Colab notebook
            start = max(0, segment.start + START_OFFSET)
            end = max(start + MIN_SEGMENT_DURATION, segment.end + END_OFFSET)
            text = segment.text.strip()

            if not text:
                continue

            # Apply name corrections and spelling fixes
            if fix_names:
                corrected = fix_names_and_spelling(text)
                if corrected != text:
                    corrections_made += 1
                    print(f"  Fixed: '{text}' -> '{corrected}'")
                text = corrected

            subtitle_count += 1
            f.write(f"{subtitle_count}\n")
            f.write(f"{format_timestamp(start)} --> {format_timestamp(end)}\n")
            f.write(f"{text}\n\n")

            if subtitle_count % 25 == 0:
                print(f"  Processed {subtitle_count} subtitles...")

    print(f"\nDone! Generated {subtitle_count} subtitles.")
    print(f"Name/spelling corrections made: {corrections_made}")
    print(f"Subtitle saved at: {output_srt}")

    # Send via Telegram if requested
    if send_telegram and telegram_chat_id:
        print("\nSending SRT via Telegram...")
        caption = f"English subtitles for: {os.path.basename(input_video)}\n{subtitle_count} subtitles | {corrections_made} name/spelling corrections applied"
        send_telegram_document(telegram_chat_id, output_srt, caption)

    return output_srt


def main():
    parser = argparse.ArgumentParser(
        description="Stable Multilingual Subtitle Translator - Generate SRT subtitles from video"
    )
    parser.add_argument("input", help="Path to video file or Google Drive URL")
    parser.add_argument("-o", "--output", help="Output SRT file path (default: same name as video)")
    parser.add_argument("-m", "--model", default=DEFAULT_MODEL_SIZE,
                        help=f"Whisper model size (default: {DEFAULT_MODEL_SIZE})")
    parser.add_argument("--model-path", default=DEFAULT_MODEL_PATH,
                        help="Local path to pre-downloaded model")
    parser.add_argument("-t", "--task", default="translate", choices=["transcribe", "translate"],
                        help="Task: 'transcribe' for original language, 'translate' for English (default: translate)")
    parser.add_argument("-l", "--language", default=None,
                        help="Source language code (default: auto-detect)")
    parser.add_argument("--beam-size", type=int, default=DEFAULT_BEAM_SIZE)
    parser.add_argument("--best-of", type=int, default=DEFAULT_BEST_OF)
    parser.add_argument("--temperature", type=float, default=DEFAULT_TEMPERATURE)
    parser.add_argument("--repetition-penalty", type=float, default=DEFAULT_REPETITION_PENALTY)
    parser.add_argument("--no-vad", action="store_true", help="Disable VAD filter")
    parser.add_argument("--no-name-fix", action="store_true", help="Disable name/spelling corrections")
    parser.add_argument("--send-telegram", action="store_true", help="Send SRT via Telegram bot")
    parser.add_argument("--telegram-chat-id", default=None, help="Telegram chat ID to send to")

    args = parser.parse_args()

    # Determine input video path
    input_video = args.input

    # If it's a URL, download first
    if input_video.startswith("http://") or input_video.startswith("https://"):
        input_video = download_video(input_video)

    output_srt = args.output
    if output_srt is None:
        base_name = os.path.splitext(os.path.basename(input_video))[0]
        output_srt = os.path.join("/home/z/my-project/download", base_name + ".srt")

    generate_subtitles(
        input_video=input_video,
        output_srt=output_srt,
        model_size=args.model,
        model_path=args.model_path,
        task=args.task,
        language=args.language,
        beam_size=args.beam_size,
        best_of=args.best_of,
        vad_filter=not args.no_vad,
        temperature=args.temperature,
        repetition_penalty=args.repetition_penalty,
        fix_names=not args.no_name_fix,
        send_telegram=args.send_telegram,
        telegram_chat_id=args.telegram_chat_id,
    )


if __name__ == "__main__":
    main()
