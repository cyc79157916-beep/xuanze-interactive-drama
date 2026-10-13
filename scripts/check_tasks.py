#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Check existing video generation tasks
"""

import os
import json
import requests
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
env_path = Path(__file__).parent / "config" / ".env"
load_dotenv(env_path)

API_KEY = os.getenv("MINIMAX_API_KEY")
QUERY_ENDPOINT = "https://api.minimaxi.com/v1/query/video_generation"
OUTPUT_DIR = Path(__file__).parent.parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

def query_task(task_id):
    """Query a task status"""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    url = f"{QUERY_ENDPOINT}?task_id={task_id}"

    try:
        response = requests.get(url, headers=headers, timeout=30)

        if response.status_code != 200:
            print(f"  Query failed: {response.status_code}")
            return None

        data = response.json()
        items = data.get("items", [])

        if not items:
            print(f"  No results found")
            return None

        for item in items:
            if item.get("task_id") == task_id:
                return item

        return None

    except Exception as e:
        print(f"  Error: {e}")
        return None

def download_video(url, save_path):
    """Download video from URL"""
    try:
        response = requests.get(url, stream=True, timeout=60)
        response.raise_for_status()

        with open(save_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)

        size_mb = save_path.stat().st_size / (1024 * 1024)
        print(f"  Downloaded: {save_path.name} ({size_mb:.2f}MB)")
        return True

    except Exception as e:
        print(f"  Download failed: {e}")
        return False

def main():
    print("Checking for task history...")
    print("=" * 60)

    # Check if there's a task log file
    log_file = Path(__file__).parent / "task_log.json"

    if not log_file.exists():
        print("No task log found.")
        print("\nPlease provide task IDs manually:")
        print("Format: task_id,scene_name")
        print("Example: 451541573021985,ep1_shot_001_office_exterior")
        print("\nOr press Enter to skip")

        task_ids = []
        while True:
            line = input("> ").strip()
            if not line:
                break
            parts = line.split(",")
            if len(parts) == 2:
                task_ids.append({"task_id": parts[0].strip(), "scene_name": parts[1].strip()})

        if not task_ids:
            print("\nNo tasks to check.")
            return
    else:
        with open(log_file, 'r', encoding='utf-8') as f:
            task_ids = json.load(f)
        print(f"Found {len(task_ids)} tasks in log")

    print("\n" + "=" * 60)
    print("Checking task status...")
    print("=" * 60)

    completed = 0
    failed = 0
    processing = 0

    for task in task_ids:
        task_id = task.get("task_id")
        scene_name = task.get("scene_name", "unknown")

        print(f"\n[{scene_name}]")
        print(f"  Task ID: {task_id}")

        task_info = query_task(task_id)

        if not task_info:
            print(f"  Status: Unknown")
            continue

        status = task_info.get("status")
        print(f"  Status: {status}")

        if status == "succeeded":
            video_url = task_info.get("task_info", {}).get("content", {}).get("url")
            if video_url:
                save_path = OUTPUT_DIR / f"{scene_name}.mp4"
                if save_path.exists():
                    print(f"  Already downloaded")
                    completed += 1
                else:
                    if download_video(video_url, save_path):
                        completed += 1
            else:
                print(f"  No video URL found")
                failed += 1

        elif status == "failed":
            error = task_info.get("error", "Unknown error")
            print(f"  Error: {error}")
            failed += 1

        else:
            print(f"  Still processing...")
            processing += 1

    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    print(f"Completed: {completed}")
    print(f"Processing: {processing}")
    print(f"Failed: {failed}")
    print("=" * 60)

if __name__ == "__main__":
    main()
