#!/usr/bin/env python3
"""
Telegram bot integration for sending subtitle files.
"""

import os
import requests

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
API_BASE = f"https://api.telegram.org/bot{BOT_TOKEN}"


def send_message(chat_id: str, text: str) -> bool:
    """Send a text message via Telegram bot."""
    url = f"{API_BASE}/sendMessage"
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    try:
        resp = requests.post(url, json=payload, timeout=30)
        return resp.status_code == 200
    except Exception as e:
        print(f"Telegram send failed: {e}")
        return False


def send_document(chat_id: str, file_path: str, caption: str = "") -> bool:
    """Send a file document via Telegram bot."""
    url = f"{API_BASE}/sendDocument"
    try:
        with open(file_path, "rb") as f:
            files = {"document": (os.path.basename(file_path), f)}
            data = {"chat_id": chat_id}
            if caption:
                data["caption"] = caption
            resp = requests.post(url, data=data, files=files, timeout=120)
            return resp.status_code == 200
    except Exception as e:
        print(f"Telegram file send failed: {e}")
        return False
