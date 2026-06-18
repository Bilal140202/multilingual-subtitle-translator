#!/usr/bin/env python3
import datetime
import os
import re
import sys
import gc

def format_timestamp(seconds):
    td = datetime.timedelta(seconds=seconds)
    total_seconds = int(td.total_seconds())
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    milliseconds = int(td.microseconds / 1000)
    return f'{hours:02}:{minutes:02}:{seconds:02},{milliseconds:03}'

def fix_names_and_spelling(text):
    name_corrections = {
        'lora': 'Rora', 'rora': 'Rora', 'roora': 'Rora', 'lo-ra': 'Rora',
        'ahyeon': 'Ahyeon', 'ah-yeon': 'Ahyeon', 'a-hyeon': 'Ahyeon', 'ah yeon': 'Ahyeon',
        'ruka': 'Ruka', 'ru-ka': 'Ruka', 'rooka': 'Ruka',
        'chiquita': 'Chiquita', 'chikita': 'Chiquita', 'chiquitta': 'Chiquita',
        'rita': 'Rita',
        'asa': 'Asa',
        'baby monster': 'Babymonster', 'baby monsters': 'Babymonster', 'babymonster': 'Babymonster',
        'ygs': 'YG', "yg's": "YG's", 'y g': 'YG',
    }
    spelling_corrections = {
        'subsribe': 'subscribe', 'subcribe': 'subscribe', 'subscribtion': 'subscription',
        'recieve': 'receive', 'definately': 'definitely', 'seperate': 'separate',
        'occured': 'occurred', 'untill': 'until', 'becuase': 'because',
        'korean': 'Korean', 'k-pop': 'K-pop', 'kpop': 'K-pop',
    }
    for wrong, correct in name_corrections.items():
        pattern = r'\b' + re.escape(wrong) + r'\b'
        text = re.sub(pattern, correct, text, flags=re.IGNORECASE)
    for wrong, correct in spelling_corrections.items():
        pattern = r'\b' + re.escape(wrong) + r'\b'
        text = re.sub(pattern, correct, text, flags=re.IGNORECASE)
    return text

# Time offset for the second part (starts at 24:30 = 1470 seconds)
TIME_OFFSET = 1470

input_video = '/home/z/my-project/download/video1_part2.mp4'
output_srt = '/home/z/my-project/download/video1_part2.srt'

from faster_whisper import WhisperModel

model_path = '/home/z/.cache/huggingface/hub/models--Systran--faster-whisper-medium/snapshots/main'
print('Loading medium model...', flush=True)
model = WhisperModel(model_path, device='cpu', compute_type='int8')

print('Translating part 2 to English...', flush=True)
segments, info = model.transcribe(
    input_video,
    task='translate',
    beam_size=5,
    best_of=5,
    vad_filter=True,
    word_timestamps=True,
    condition_on_previous_text=False,
    temperature=0.0,
    compression_ratio_threshold=2.2,
    log_prob_threshold=-1.0,
    no_speech_threshold=0.6,
    repetition_penalty=1.2
)

print(f'Detected language: {info.language} ({info.language_probability:.2f})', flush=True)
print(f'Duration: {info.duration:.1f}s', flush=True)

corrections_made = 0
subtitle_count = 0
with open(output_srt, 'w', encoding='utf-8') as f:
    for segment in segments:
        # Add time offset for part 2
        start = max(0, segment.start + TIME_OFFSET - 0.10)
        end = max(start + 0.1, segment.end + TIME_OFFSET - 0.03)
        text = segment.text.strip()
        if not text:
            continue
        corrected = fix_names_and_spelling(text)
        if corrected != text:
            corrections_made += 1
            print(f'  Fixed: "{text}" -> "{corrected}"', flush=True)
        text = corrected
        subtitle_count += 1
        f.write(f'{subtitle_count}\n')
        f.write(f'{format_timestamp(start)} --> {format_timestamp(end)}\n')
        f.write(f'{text}\n\n')
        if subtitle_count % 25 == 0:
            print(f'  Processed {subtitle_count} subtitles...', flush=True)

print(f'\nDone! Generated {subtitle_count} subtitles for part 2.', flush=True)
print(f'Name/spelling corrections: {corrections_made}', flush=True)
print(f'Saved to: {output_srt}', flush=True)
