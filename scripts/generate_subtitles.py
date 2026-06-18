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
"""

import os
import sys
import datetime
import argparse
import subprocess
import re

# =========================
# CONFIGURATION (defaults)
# =========================
DEFAULT_MODEL_SIZE = "large-v3"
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


def format_timestamp(seconds: float) -> str:
    """Convert seconds to SRT timestamp format HH:MM:SS,mmm"""
    td = datetime.timedelta(seconds=seconds)
    total_seconds = int(td.total_seconds())
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    milliseconds = int(td.microseconds / 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02},{milliseconds:03}"


def download_from_drive(url: str, output_dir: str = "/home/z/my-project/download") -> str:
    """Download a video from Google Drive using gdown."""
    import gdown

    os.makedirs(output_dir, exist_ok=True)

    # Handle different Google Drive URL formats
    # Format 1: https://drive.google.com/file/d/FILE_ID/view?usp=sharing
    # Format 2: https://drive.google.com/open?id=FILE_ID
    # Format 3: https://drive.google.com/uc?id=FILE_ID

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
        # Try fuzzy download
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
    print(f"Model size: {model_size}")
    print(f"Task: {task}")

    if device == "cpu":
        print("\nNote: Running on CPU. This will be slower than GPU.")
        print("For faster processing, consider using a smaller model like 'base', 'small', or 'medium'.")
        print("Large-v3 on CPU can take 10-30x real-time depending on the processor.\n")

    from faster_whisper import WhisperModel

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

    subtitle_count = 0
    with open(output_srt, "w", encoding="utf-8") as f:
        for segment in segments:
            # Apply timestamp adjustments from Colab notebook
            start = max(0, segment.start + START_OFFSET)
            end = max(start + MIN_SEGMENT_DURATION, segment.end + END_OFFSET)
            text = segment.text.strip()

            if not text:
                continue

            subtitle_count += 1
            f.write(f"{subtitle_count}\n")
            f.write(f"{format_timestamp(start)} --> {format_timestamp(end)}\n")
            f.write(f"{text}\n\n")

            if subtitle_count % 25 == 0:
                print(f"  Processed {subtitle_count} subtitles...")

    print(f"\nDone! Generated {subtitle_count} subtitles.")
    print(f"Subtitle saved at: {output_srt}")
    return output_srt


def main():
    parser = argparse.ArgumentParser(
        description="Stable Multilingual Subtitle Translator - Generate SRT subtitles from video"
    )
    parser.add_argument("input", help="Path to video file or Google Drive URL")
    parser.add_argument("-o", "--output", help="Output SRT file path (default: same name as video)")
    parser.add_argument("-m", "--model", default=DEFAULT_MODEL_SIZE,
                        help=f"Whisper model size (default: {DEFAULT_MODEL_SIZE})")
    parser.add_argument("-t", "--task", default="translate", choices=["transcribe", "translate"],
                        help="Task: 'transcribe' for original language, 'translate' for English (default: translate)")
    parser.add_argument("-l", "--language", default=None,
                        help="Source language code (default: auto-detect)")
    parser.add_argument("--beam-size", type=int, default=DEFAULT_BEAM_SIZE)
    parser.add_argument("--best-of", type=int, default=DEFAULT_BEST_OF)
    parser.add_argument("--temperature", type=float, default=DEFAULT_TEMPERATURE)
    parser.add_argument("--repetition-penalty", type=float, default=DEFAULT_REPETITION_PENALTY)
    parser.add_argument("--no-vad", action="store_true", help="Disable VAD filter")
    parser.add_argument("--small-model", action="store_true",
                        help="Use 'small' model instead of large-v3 (faster on CPU)")

    args = parser.parse_args()

    # Determine input video path
    input_video = args.input

    # If it's a URL, download first
    if input_video.startswith("http://") or input_video.startswith("https://"):
        input_video = download_video(input_video)

    # Use smaller model if requested
    model_size = "small" if args.small_model else args.model

    output_srt = args.output
    if output_srt is None:
        # Save SRT to download directory
        base_name = os.path.splitext(os.path.basename(input_video))[0]
        output_srt = os.path.join("/home/z/my-project/download", base_name + ".srt")

    generate_subtitles(
        input_video=input_video,
        output_srt=output_srt,
        model_size=model_size,
        task=args.task,
        language=args.language,
        beam_size=args.beam_size,
        best_of=args.best_of,
        vad_filter=not args.no_vad,
        temperature=args.temperature,
        repetition_penalty=args.repetition_penalty,
    )


if __name__ == "__main__":
    main()
