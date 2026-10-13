#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fixed batch video generation for Episode 1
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
RETRIEVE_URL = "https://api.minimaxi.com/v1/files/retrieve"
OUTPUT_DIR = Path(__file__).parent.parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

def create_task(shot):
    """Create video generation task"""
    payload = {
        "model": "video-01",
        "content": [{"type": "text", "text": shot["prompt"]}],
        "duration": shot.get("duration", 5),
        "resolution": shot.get("resolution", "768P"),
        "ratio": shot.get("ratio", "16:9")
    }

    response = requests.post(CREATE_URL, headers=headers, json=payload, timeout=30)

    if response.status_code != 200:
        raise Exception(f"Create failed: {response.status_code} - {response.text}")

    data = response.json()
    task_id = data.get("task_id")

    if not task_id:
        raise Exception(f"No task_id in response: {data}")

    return task_id

def query_status(task_id):
    """Query task status"""
    response = requests.get(f"{QUERY_URL}?task_id={task_id}", headers=headers, timeout=30)

    if response.status_code != 200:
        return None

    data = response.json()
    # The actual response format
    status = data.get("status")

    return {
        "status": status,
        "file_id": data.get("file_id"),
        "task_id": task_id
    }

def download_video(file_id, save_path):
    """Download video using file_id"""
    # Get download URL
    resp = requests.get(f"{RETRIEVE_URL}?file_id={file_id}", headers=headers, timeout=30)

    if resp.status_code != 200:
        raise Exception(f"Retrieve failed: {resp.status_code}")

    data = resp.json()
    download_url = data.get("file", {}).get("download_url")

    if not download_url:
        raise Exception(f"No download_url in response: {data}")

    # Download video
    video_resp = requests.get(download_url, stream=True, timeout=120)
    video_resp.raise_for_status()

    with open(save_path, 'wb') as f:
        for chunk in video_resp.iter_content(8192):
            f.write(chunk)

    return save_path.stat().st_size / (1024 * 1024)

def main():
    # Load shots
    with open('shots/episode1_9min.json', 'r', encoding='utf-8') as f:
        all_shots = json.load(f)

    print("Episode 1 Complete Video Generation")
    print("=" * 60)
    print(f"Total shots: {len(all_shots)}")
    print(f"Estimated time: {len(all_shots) * 2}-{len(all_shots) * 4} minutes")
    print("=" * 60)

    # Phase 1: Submit all tasks
    print("\n[Phase 1/2] Submitting all tasks...")
    print("-" * 60)

    tasks = []

    for i, shot in enumerate(all_shots, 1):
        scene_name = shot["scene_name"]
        print(f"[{i}/{len(all_shots)}] {scene_name}...", end=" ")

        try:
            task_id = create_task(shot)
            tasks.append({
                "scene_name": scene_name,
                "task_id": task_id,
                "index": i
            })
            print(f"OK (task {task_id})")
        except Exception as e:
            print(f"FAILED: {e}")
            tasks.append({
                "scene_name": scene_name,
                "task_id": None,
                "index": i,
                "error": str(e)
            })

    # Save task log
    log_file = Path(__file__).parent / "tasks_all_ep1.json"
    with open(log_file, 'w', encoding='utf-8') as f:
        json.dump(tasks, f, indent=2, ensure_ascii=False)

    submitted = len([t for t in tasks if t.get("task_id")])
    print(f"\n{submitted}/{len(all_shots)} tasks submitted successfully")

    if submitted == 0:
        print("No tasks to process!")
        return

    # Phase 2: Wait and download
    print("\n[Phase 2/2] Waiting for completion and downloading...")
    print("-" * 60)
    print("Checking every 20 seconds...")

    completed = 0
    max_wait = 1200  # 20 minutes total
    start_time = time.time()

    while completed < submitted and (time.time() - start_time) < max_wait:
        time.sleep(20)

        elapsed = int(time.time() - start_time)
        print(f"\n[{elapsed}s] Checking status... ({completed}/{submitted} completed)")

        for task in tasks:
            if task.get("downloaded") or not task.get("task_id"):
                continue

            scene_name = task["scene_name"]
            task_id = task["task_id"]

            try:
                status_info = query_status(task_id)

                if not status_info:
                    continue

                status = status_info.get("status")

                if status == "Success":
                    file_id = status_info.get("file_id")

                    if file_id:
                        save_path = OUTPUT_DIR / f"{scene_name}.mp4"
                        size = download_video(file_id, save_path)

                        task["downloaded"] = True
                        task["file_id"] = file_id
                        task["size_mb"] = size

                        completed += 1
                        print(f"  [{completed}/{submitted}] {scene_name}: {size:.2f}MB")

                        # Update log
                        with open(log_file, 'w', encoding='utf-8') as f:
                            json.dump(tasks, f, indent=2, ensure_ascii=False)

                elif status and status != "Processing":
                    task["downloaded"] = False
                    task["error"] = f"Unexpected status: {status}"
                    completed += 1
                    print(f"  [{completed}/{submitted}] {scene_name}: FAILED - {status}")

            except Exception as e:
                print(f"  {scene_name}: Error - {e}")

    # Final summary
    print("\n" + "=" * 60)
    print("Generation Complete!")
    print("=" * 60)

    success = len([t for t in tasks if t.get("downloaded")])
    failed = submitted - success

    print(f"Success: {success}/{submitted}")
    print(f"Failed: {failed}/{submitted}")
    print(f"\nVideos saved to: {OUTPUT_DIR}")
    print(f"Task log: {log_file}")

    if success > 0:
        print("\nNext steps:")
        print("1. Review generated videos")
        print("2. Use FFmpeg to concatenate all clips")
        print("3. Add audio narration with TTS")

if __name__ == "__main__":
    main()
