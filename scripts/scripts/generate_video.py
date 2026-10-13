#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
minimax H3 视频生成工具
完整的视频生成、查询、下载流程
"""

import os
import sys
import requests
import json
import time
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
config_dir = Path(__file__).parent.parent / 'config'
env_path = config_dir / '.env'
load_dotenv(env_path)

MINIMAX_API_KEY = os.getenv('MINIMAX_API_KEY')
CREATE_ENDPOINT = "https://api.minimaxi.com/v2/video_generation"
QUERY_ENDPOINT = "https://api.minimaxi.com/v2/query/video_generation"

def create_video_task(prompt, duration=5, resolution="768P", ratio="16:9"):
    """
    创建视频生成任务

    Args:
        prompt: 场景描述文本
        duration: 视频时长（秒），默认5秒
        resolution: 分辨率，可选: 480P, 768P, 2K
        ratio: 宽高比，可选: 16:9, 4:3, 1:1, 3:4, 9:16, 21:9

    Returns:
        task_id 或 None
    """
    headers = {
        "Authorization": f"Bearer {MINIMAX_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": "MiniMax-H3",
        "content": [
            {
                "type": "text",
                "text": prompt
            }
        ],
        "duration": duration,
        "resolution": resolution,
        "ratio": ratio
    }

    print(f"Creating video generation task...")
    print(f"  Duration: {duration}s")
    print(f"  Resolution: {resolution}")
    print(f"  Ratio: {ratio}")
    print(f"  Prompt: {prompt[:100]}...")
    print()

    try:
        response = requests.post(CREATE_ENDPOINT, headers=headers, json=payload, timeout=30)

        if response.status_code == 200:
            result = response.json()
            task_id = result.get('task_id')

            if task_id:
                print(f"[SUCCESS] Task created: {task_id}")
                return task_id
            else:
                print(f"[ERROR] No task_id in response")
                print(f"Response: {json.dumps(result, indent=2, ensure_ascii=False)}")
                return None
        else:
            print(f"[ERROR] API returned error: {response.status_code}")
            print(f"Response: {response.text}")
            return None

    except Exception as e:
        print(f"[ERROR] Exception: {str(e)}")
        return None

def query_task_status(task_id, max_wait_seconds=300):
    """
    查询任务状态，直到完成或超时

    Args:
        task_id: 任务ID
        max_wait_seconds: 最大等待时间（秒），默认5分钟

    Returns:
        (status, task_info) 元组
    """
    headers = {
        "Authorization": f"Bearer {MINIMAX_API_KEY}",
        "Content-Type": "application/json"
    }

    query_url = f"{QUERY_ENDPOINT}?task_id={task_id}"
    start_time = time.time()
    attempt = 0

    print(f"\nQuerying task status: {task_id}")
    print(f"Max wait time: {max_wait_seconds}s")
    print()

    while time.time() - start_time < max_wait_seconds:
        attempt += 1
        elapsed = int(time.time() - start_time)
        print(f"[{elapsed}s] Attempt {attempt}...", end=" ")

        try:
            response = requests.get(query_url, headers=headers, timeout=10)

            if response.status_code == 200:
                data = response.json()
                items = data.get('items', [])

                # 找到当前任务
                task_info = None
                for item in items:
                    if item.get('id') == task_id:
                        task_info = item
                        break

                if task_info:
                    status = task_info.get('status')
                    print(f"Status: {status}")

                    if status == 'succeeded':
                        print("\n[SUCCESS] Video generation completed!")
                        return 'succeeded', task_info
                    elif status == 'failed':
                        print("\n[ERROR] Video generation failed!")
                        return 'failed', task_info
                    else:
                        # 仍在处理中
                        time.sleep(5)
                else:
                    print("Task not found in response")
                    time.sleep(5)
            else:
                print(f"Query error: {response.status_code}")
                time.sleep(5)

        except Exception as e:
            print(f"Exception: {str(e)}")
            time.sleep(5)

    print(f"\n[TIMEOUT] Task did not complete within {max_wait_seconds}s")
    return 'timeout', None

def download_video(video_url, output_path):
    """
    下载视频文件

    Args:
        video_url: 视频下载URL
        output_path: 保存路径

    Returns:
        是否成功
    """
    print(f"\nDownloading video...")
    print(f"  URL: {video_url[:80]}...")
    print(f"  Output: {output_path}")

    try:
        response = requests.get(video_url, timeout=120)

        if response.status_code == 200:
            # 确保输出目录存在
            output_path.parent.mkdir(parents=True, exist_ok=True)

            # 保存文件
            output_path.write_bytes(response.content)
            size_mb = len(response.content) / 1024 / 1024

            print(f"[SUCCESS] Downloaded! Size: {size_mb:.2f} MB")
            return True
        else:
            print(f"[ERROR] Download failed: {response.status_code}")
            return False

    except Exception as e:
        print(f"[ERROR] Exception: {str(e)}")
        return False

def generate_video(prompt, output_filename, duration=5, resolution="768P", ratio="16:9"):
    """
    完整的视频生成流程：创建任务 -> 查询状态 -> 下载视频

    Args:
        prompt: 场景描述
        output_filename: 输出文件名（不含路径）
        duration: 视频时长
        resolution: 分辨率
        ratio: 宽高比

    Returns:
        视频保存路径 或 None
    """
    print("=" * 70)
    print("minimax H3 Video Generation")
    print("=" * 70)
    print()

    # Step 1: 创建任务
    task_id = create_video_task(prompt, duration, resolution, ratio)
    if not task_id:
        return None

    # Step 2: 查询状态
    status, task_info = query_task_status(task_id)
    if status != 'succeeded' or not task_info:
        return None

    # Step 3: 获取下载URL
    video_url = task_info.get('content', {}).get('url')
    if not video_url:
        print("[ERROR] No video URL in response")
        return None

    # Step 4: 下载视频
    output_dir = Path(__file__).parent.parent / 'output'
    output_path = output_dir / output_filename

    if download_video(video_url, output_path):
        print()
        print("=" * 70)
        print(f"[SUCCESS] Video saved to: {output_path}")
        print("=" * 70)
        return output_path
    else:
        return None

if __name__ == "__main__":
    # 测试场景
    test_prompt = """
Wide shot of modern office meeting room, rectangular conference table with 8 people sitting,
large LED screen on wall showing performance chart with red numbers at bottom,
fluorescent lighting creates cold atmosphere, laptops and water glasses on table,
people looking anxious at screen, professional business attire,
camera slowly pushes forward
""".strip()

    result = generate_video(
        prompt=test_prompt,
        output_filename="test_meeting_room.mp4",
        duration=5,
        resolution="768P",
        ratio="16:9"
    )

    if result:
        print(f"\nVideo generated successfully: {result}")
        sys.exit(0)
    else:
        print("\nVideo generation failed")
        sys.exit(1)
