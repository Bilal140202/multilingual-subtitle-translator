#!/usr/bin/env python3
"""
Utility to download videos from Google Drive or direct URLs.
"""

import os
import re
import subprocess


def download_from_drive(url: str, output_dir: str = "/home/z/my-project/download") -> str:
    """Download a video from Google Drive using gdown."""
    import gdown

    os.makedirs(output_dir, exist_ok=True)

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

    filename = url.split("/")[-1].split("?")[0]
    if not filename.endswith((".mp4", ".mkv", ".avi", ".mov", ".webm", ".flv")):
        filename = "downloaded_video.mp4"

    output_path = os.path.join(output_dir, filename)
    print(f"Downloading video from: {url}")
    subprocess.run(["wget", "-q", "--show-progress", "-O", output_path, url], check=True)
    return output_path
