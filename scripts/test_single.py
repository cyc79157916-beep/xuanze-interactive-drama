#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Simple single video test - complete workflow
"""

import os
import time
import requests
from pathlib import Path
from dotenv import load_dotenv

# Load config
env_path = Path(__file__).parent / "config" / ".env"
load_dotenv(env_path)

API_KEY = os.getenv("MINIMAX_API_KEY")
CREATE_URL = "https://api.minimaxi.com/v1/video_generation"
QUERY_URL = "https://api.minimaxi.com/v1/query/video_generation"
OUTPUT_DIR = Path(__file__).parent.parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

print("=" * 60)
print("Single Video Generation Test")
print("=" * 60)

# Step 1: Create task
print("\n[Step 1] Creating video task...")

payload = {
    "model": "video-01",
    "content": [{"type": "text", "text": "Modern office building exterior at dawn, glass curtain wall reflecting sunrise, corporate logo visible"}],
    "duration": 5,
    "resolution": "768P",
    "ratio": "16:9"
}

response = requests.post(CREATE_URL, headers=headers, json=payload, timeout=30)

print(f"Status: {response.status_code}")

if response.status_code != 200:
    print(f"Failed: {response.text}")
    exit(1)

data = response.json()
task_id = data.get("task_id")

if not task_id:
    print(f"No task_id in response: {data}")
    exit(1)

print(f"Task created: {task_id}")

# Step 2: Wait and query
print(f"\n[Step 2] Waiting for completion...")

max_attempts = 80  # 20 minutes
attempt = 0

while attempt < max_attempts:
    time.sleep(15)
    attempt += 1

    query_response = requests.get(f"{QUERY_URL}?task_id={task_id}", headers=headers, timeout=30)

    if query_response.status_code != 200:
        print(f"  [{attempt*15}s] Query failed: {query_response.status_code}")
        continue

    result = query_response.json()
    items = result.get("items", [])

    if not items:
        print(f"  [{attempt*15}s] No status yet...")
        continue

    task_info = items[0]
    status = task_info.get("status")

    print(f"  [{attempt*15}s] Status: {status}")

    if status == "succeeded":
        print("\n[Step 3] Video ready! Downloading...")

        video_url = task_info.get("task_info", {}).get("content", {}).get("url")

        if not video_url:
            print("No video URL found")
            exit(1)

        video_response = requests.get(video_url, stream=True, timeout=60)
        save_path = OUTPUT_DIR / "test_single.mp4"

        with open(save_path, 'wb') as f:
            for chunk in video_response.iter_content(chunk_size=8192):
                f.write(chunk)

        size_mb = save_path.stat().st_size / (1024 * 1024)

        print(f"\nSUCCESS!")
        print(f"Video saved: {save_path}")
        print(f"Size: {size_mb:.2f}MB")
        exit(0)

    elif status == "failed":
        error = task_info.get("error", "Unknown")
        print(f"\nFAILED: {error}")
        exit(1)

print(f"\nTimeout after {max_attempts * 15}s")
print(f"Task ID: {task_id}")
print("Task may still be processing, check later")
