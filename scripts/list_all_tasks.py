#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
List and check all recent video generation tasks
"""

import os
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

def list_all_tasks():
    """Query all recent tasks"""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    print("Querying all recent tasks...")
    print("=" * 60)

    try:
        # Query without task_id to get all recent tasks
        response = requests.get(QUERY_ENDPOINT, headers=headers, timeout=30)

        print(f"Status Code: {response.status_code}")

        if response.status_code != 200:
            print(f"Query failed: {response.text}")
            return []

        data = response.json()
        items = data.get("items", [])

        print(f"Found {len(items)} tasks\n")

        return items

    except Exception as e:
        print(f"Error: {e}")
        return []

def download_video(url, save_path):
    """Download video from URL"""
    try:
        response = requests.get(url, stream=True, timeout=60)
        response.raise_for_status()

        with open(save_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)

        size_mb = save_path.stat().st_size / (1024 * 1024)
        return size_mb

    except Exception as e:
        print(f"    Download failed: {e}")
        return None

def main():
    items = list_all_tasks()

    if not items:
        print("No tasks found or query failed.")
        return

    print("=" * 60)
    print("Task Status Summary")
    print("=" * 60)

    succeeded = []
    failed = []
    processing = []

    for item in items:
        task_id = item.get("task_id")
        status = item.get("status")

        print(f"\nTask ID: {task_id}")
        print(f"  Status: {status}")

        if status == "succeeded":
            video_url = item.get("task_info", {}).get("content", {}).get("url")
            if video_url:
                print(f"  Video URL: {video_url[:60]}...")

                # Try to download
                save_path = OUTPUT_DIR / f"task_{task_id}.mp4"
                if save_path.exists():
                    print(f"  Already exists: {save_path.name}")
                else:
                    print(f"  Downloading...")
                    size = download_video(video_url, save_path)
                    if size:
                        print(f"  Saved: {save_path.name} ({size:.2f}MB)")

                succeeded.append(item)
            else:
                print(f"  No video URL")
                failed.append(item)

        elif status == "failed":
            error = item.get("error", "Unknown")
            print(f"  Error: {error}")
            failed.append(item)

        elif status is None or status == "processing":
            print(f"  Still processing...")
            processing.append(item)

    print("\n" + "=" * 60)
    print("Final Summary")
    print("=" * 60)
    print(f"Succeeded: {len(succeeded)}")
    print(f"Processing: {len(processing)}")
    print(f"Failed: {len(failed)}")
    print("=" * 60)

    if succeeded:
        print(f"\nVideos saved to: {OUTPUT_DIR}")

if __name__ == "__main__":
    main()
