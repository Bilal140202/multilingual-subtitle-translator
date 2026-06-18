#!/usr/bin/env python3
"""
Name and spelling correction module for Babymonster subtitle content.
"""

import re

# Babymonster member name corrections
NAME_CORRECTIONS = {
    # Rora - commonly misrecognized by Whisper
    "lora": "Rora",
    "rora": "Rora",
    "roora": "Rora",
    "lo-ra": "Rora",
    "laura": "Rora",
    # Ahyeon
    "ahyeon": "Ahyeon",
    "ah-yeon": "Ahyeon",
    "a-hyeon": "Ahyeon",
    "ah yeon": "Ahyeon",
    # Ruka
    "ruka": "Ruka",
    "ru-ka": "Ruka",
    "rooka": "Ruka",
    # Chiquita
    "chiquita": "Chiquita",
    "chikita": "Chiquita",
    "chiquitta": "Chiquita",
    # Rita - many Whisper misrecognitions found
    "rita": "Rita",
    "barita": "Rita",
    "parita": "Rita",
    "harita": "Rita",
    # Asa
    "asa": "Asa",
    "asan": "Asa",
    # Group name
    "baby monster": "Babymonster",
    "baby monsters": "Babymonster",
    "babymonsters": "Babymonster",
    "babymonster": "Babymonster",
    # YG
    "ygs": "YG",
    "yg's": "YG's",
    "y g": "YG",
}

# General spelling corrections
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
    # Apply name corrections (case-insensitive word matching)
    for wrong, correct in NAME_CORRECTIONS.items():
        pattern = r'\b' + re.escape(wrong) + r'\b'
        text = re.sub(pattern, correct, text, flags=re.IGNORECASE)

    # Apply spelling corrections
    for wrong, correct in SPELLING_CORRECTIONS.items():
        pattern = r'\b' + re.escape(wrong) + r'\b'
        text = re.sub(pattern, correct, text, flags=re.IGNORECASE)

    return text
