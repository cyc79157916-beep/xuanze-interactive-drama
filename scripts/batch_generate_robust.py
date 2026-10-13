#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Robust batch video generation with resume support
"""

import os
import time
import json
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

TASK_LOG = Path(__file__).parent / "tasks_ep1.json"

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

def create_task(shot):
    """Create a video generation task"""
    payload = {
        "model": "video-01",
        "content": [{"type": "text", "text": shot["prompt"]}],
        "duration": shot.get("duration", 5),
        "resolution": shot.get("resolution", "768P"),
        "ratio": shot.get("ratio", "16:9")
    }

    response = requests.post(CREATE_URL, headers=headers, json=payload, timeout=30)

    if response.status_code != 200:
        raise Exception(f"API error: {response.status_code} - {response.text}")

    data = response.json()
    task_id = data.get("task_id")

    if not task_id:
        raise Exception(f"No task_id: {data}")

    return task_id

def query_task(task_id):
    """Query task status"""
    response = requests.get(f"{QUERY_URL}?task_id={task_id}", headers=headers, timeout=30)

    if response.status_code != 200:
        return None

    result = response.json()
    items = result.get("items", [])

    if not items:
        return None

    return items[0]

def download_video(url, save_path):
    """Download video"""
    response = requests.get(url, stream=True, timeout=60)
    response.raise_for_status()

    with open(save_path, 'wb') as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)

    return save_path.stat().st_size / (1024 * 1024)

def main():
    # Load shots
    with open('shots/episode1_9min.json', 'r', encoding='utf-8') as f:
        all_shots = json.load(f)

    # Only first 3 for testing
    shots = all_shots[:3]

    print("Batch Video Generation with Resume Support")
    print("=" * 60)
    print(f"Total shots: {len(shots)}")
    print("=" * 60)

    # Load or create task log
    if TASK_LOG.exists():
        with open(TASK_LOG, 'r', encoding='utf-8') as f:
            tasks = json.load(f)
        print(f"Loaded {len(tasks)} existing tasks from log")
    else:
        tasks = []

    # Step 1: Submit all tasks
    print("\n[Phase 1] Submitting tasks...")
    print("-" * 60)

    for i, shot in enumerate(shots):
        scene_name = shot["scene_name"]

        # Check if already submitted
        existing = next((t for t in tasks if t["scene_name"] == scene_name), None)

        if existing:
            print(f"[{i+1}/{len(shots)}] {scene_name}: already submitted (task {existing['task_id']})")
            continue

        print(f"[{i+1}/{len(shots)}] {scene_name}: submitting...")

        try:
            task_id = create_task(shot)

            task_record = {
                "scene_name": scene_name,
                "task_id": task_id,
                "status": "submitted",
                "prompt": shot["prompt"][:100] + "..."
            }

            tasks.append(task_record)

            # Save immediately
            with open(TASK_LOG, 'w', encoding='utf-8') as f:
                json.dump(tasks, f, indent=2, ensure_ascii=False)

            print(f"  Task ID: {task_id}")

        except Exception as e:
            print(f"  Failed: {e}")

    print(f"\n{len(tasks)} tasks submitted")

    # Step 2: Wait and download
    print("\n[Phase 2] Waiting for completion...")
    print("-" * 60)
    print("Checking every 20 seconds, max 20 minutes per task...")

    completed = 0
    max_checks = 60  # 20 minutes

    while completed < len(tasks):
        time.sleep(20)

        print(f"\nChecking status... ({completed}/{len(tasks)} completed)")

        for task in tasks:
            if task.get("downloaded"):
                continue

            scene_name = task["scene_name"]
            task_id = task["task_id"]

            try:
                info = query_task(task_id)

                if not info:
                    continue

                status = info.get("status")

                if status == "succeeded":
                    video_url = info.get("task_info", {}).get("content", {}).get("url")

                    if video_url:
                        save_path = OUTPUT_DIR / f"{scene_name}.mp4"
                        size = download_video(video_url, save_path)

                        task["downloaded"] = True
                        task["status"] = "completed"
                        task["file"] = str(save_path)

                        completed += 1

                        print(f"  [{completed}/{len(tasks)}] {scene_name}: downloaded ({size:.2f}MB)")

                        # Update log
                        with open(TASK_LOG, 'w', encoding='utf-8') as f:
                            json.dump(tasks, f, indent=2, ensure_ascii=False)

                elif status == "failed":
                    task["status"] = "failed"
                    task["error"] = info.get("error", "Unknown")
                    completed += 1
                    print(f"  [{completed}/{len(tasks)}] {scene_name}: FAILED")

            except Exception as e:
                print(f"  {scene_name}: error checking - {e}")

    print("\n" + "=" * 60)
    print("Generation Complete!")
    print("=" * 60)

    success = len([t for t in tasks if t.get("downloaded")])
    failed = len([t for t in tasks if t.get("status") == "failed"])

    print(f"Success: {success}/{len(tasks)}")
    print(f"Failed: {failed}/{len(tasks)}")
    print(f"\nVideos saved to: {OUTPUT_DIR}")
    print(f"Task log: {TASK_LOG}")

if __name__ == "__main__":
    main()
