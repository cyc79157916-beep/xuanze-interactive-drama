#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Check status of submitted tasks
"""

import json
import requests
from pathlib import Path
from dotenv import load_dotenv
import os

env_path = Path(__file__).parent / "config" / ".env"
load_dotenv(env_path)

API_KEY = os.getenv("MINIMAX_API_KEY")
QUERY_URL = "https://api.minimaxi.com/v1/query/video_generation"
OUTPUT_DIR = Path(__file__).parent.parent / "output"
TASK_LOG = Path(__file__).parent / "tasks_ep1.json"

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

with open(TASK_LOG, 'r', encoding='utf-8') as f:
    tasks = json.load(f)

print("Checking status of 3 submitted tasks...")
print("=" * 60)

for task in tasks:
    scene_name = task["scene_name"]
    task_id = task["task_id"]

    print(f"\n{scene_name}")
    print(f"  Task ID: {task_id}")

    try:
        response = requests.get(f"{QUERY_URL}?task_id={task_id}", headers=headers, timeout=30)

        if response.status_code != 200:
            print(f"  Query failed: {response.status_code}")
            continue

        result = response.json()
        items = result.get("items", [])

        if not items:
            print(f"  Status: No info yet")
            continue

        info = items[0]
        status = info.get("status")

        print(f"  Status: {status}")

        if status == "succeeded":
            video_url = info.get("task_info", {}).get("content", {}).get("url")
            if video_url:
                print(f"  Video URL: {video_url[:60]}...")

                # Download
                save_path = OUTPUT_DIR / f"{scene_name}.mp4"
                if save_path.exists():
                    print(f"  Already downloaded")
                else:
                    print(f"  Downloading...")
                    vid_response = requests.get(video_url, stream=True, timeout=60)
                    with open(save_path, 'wb') as f:
                        for chunk in vid_response.iter_content(8192):
                            f.write(chunk)
                    size = save_path.stat().st_size / (1024 * 1024)
                    print(f"  Saved: {size:.2f}MB")

        elif status == "failed":
            error = info.get("error", "Unknown")
            print(f"  Error: {error}")

    except Exception as e:
        print(f"  Error: {e}")

print("\n" + "=" * 60)
