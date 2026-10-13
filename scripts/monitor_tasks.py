#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Continuous monitoring - checks every 30s
"""

import json
import requests
import time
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

def check_and_download():
    with open(TASK_LOG, 'r', encoding='utf-8') as f:
        tasks = json.load(f)

    completed = 0
    processing = 0
    failed = 0

    for task in tasks:
        if task.get("downloaded"):
            completed += 1
            continue

        scene_name = task["scene_name"]
        task_id = task["task_id"]

        try:
            response = requests.get(f"{QUERY_URL}?task_id={task_id}", headers=headers, timeout=30)
            if response.status_code != 200:
                processing += 1
                continue

            result = response.json()
            items = result.get("items", [])

            if not items:
                processing += 1
                continue

            info = items[0]
            status = info.get("status")

            if status == "succeeded":
                video_url = info.get("task_info", {}).get("content", {}).get("url")
                if video_url:
                    save_path = OUTPUT_DIR / f"{scene_name}.mp4"

                    print(f"[DOWNLOAD] {scene_name}")

                    vid_response = requests.get(video_url, stream=True, timeout=60)
                    with open(save_path, 'wb') as f:
                        for chunk in vid_response.iter_content(8192):
                            f.write(chunk)

                    size = save_path.stat().st_size / (1024 * 1024)
                    print(f"  Saved: {size:.2f}MB\n")

                    task["downloaded"] = True
                    task["status"] = "completed"

                    # Update log
                    with open(TASK_LOG, 'w', encoding='utf-8') as f:
                        json.dump(tasks, f, indent=2, ensure_ascii=False)

                    completed += 1
                else:
                    processing += 1

            elif status == "failed":
                print(f"[FAILED] {scene_name}: {info.get('error', 'Unknown')}\n")
                task["status"] = "failed"
                failed += 1

                with open(TASK_LOG, 'w', encoding='utf-8') as f:
                    json.dump(tasks, f, indent=2, ensure_ascii=False)
            else:
                processing += 1

        except Exception as e:
            print(f"[ERROR] {scene_name}: {e}")
            processing += 1

    return completed, processing, failed, len(tasks)

print("Monitoring 3 video tasks...")
print("Checking every 30 seconds")
print("Press Ctrl+C to stop")
print("=" * 60)

check_count = 0

while True:
    check_count += 1
    completed, processing, failed, total = check_and_download()

    print(f"[Check #{check_count}] Completed: {completed}/{total}, Processing: {processing}, Failed: {failed}")

    if completed + failed >= total:
        print("\nAll tasks finished!")
        break

    time.sleep(30)

print("\n" + "=" * 60)
print("FINAL RESULTS")
print("=" * 60)
print(f"Completed: {completed}")
print(f"Failed: {failed}")
print(f"\nVideos saved to: {OUTPUT_DIR}")
