#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
minimax H3 真实视频生成测试（使用正确的video_generation接口）
根据官方文档：https://platform.minimax.io/docs/api-reference/video-generation-v2-create
"""

import os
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

# 正确的接口地址
CREATE_ENDPOINT = "https://api.minimaxi.com/v2/video_generation"
QUERY_ENDPOINT = "https://api.minimaxi.com/v2/query/video_generation"

print("=" * 70)
print("minimax H3 Real Video Generation Test")
print("=" * 70)
print(f"API Key: {MINIMAX_API_KEY[:25]}...{MINIMAX_API_KEY[-15:]}")
print(f"Create Endpoint: {CREATE_ENDPOINT}")
print(f"Query Endpoint: {QUERY_ENDPOINT}")
print("=" * 70)
print()

# 测试场景prompt
test_prompt = """
Wide shot of modern office meeting room, rectangular conference table with 8 people sitting,
large LED screen on wall showing performance chart with red numbers at bottom,
fluorescent lighting creates cold atmosphere, laptops and water glasses on table,
people looking anxious at screen, professional business attire,
camera slowly pushes forward
""".strip()

print("Starting real video generation...")
print()

# Step 1: 创建视频生成任务
print("=" * 70)
print("[Step 1/3] Creating video generation task...")
print(f"Scene: Meeting room with performance chart")
print()
print(f"Prompt (first 100 chars): {test_prompt[:100]}...")
print(f"Duration: 5 seconds")
print(f"Aspect Ratio: 16:9")
print()

headers = {
    "Authorization": f"Bearer {MINIMAX_API_KEY}",
    "Content-Type": "application/json"
}

# 请求体（根据官方文档，v2接口使用content数组）
payload = {
    "model": "MiniMax-H3",
    "content": [
        {
            "type": "text",
            "text": test_prompt
        }
    ],
    "duration": 5,  # 视频时长（秒）
    "resolution": "768P",  # 分辨率：480P、768P 或 2K
    "ratio": "16:9"  # 宽高比
}

print(f"Calling API: {CREATE_ENDPOINT}")
print()

try:
    response = requests.post(CREATE_ENDPOINT, headers=headers, json=payload, timeout=30)
    print(f"Status Code: {response.status_code}")

    if response.status_code == 200:
        result = response.json()
        print(f"Response: {json.dumps(result, indent=2, ensure_ascii=False)}")

        task_id = result.get('task_id')
        if task_id:
            print()
            print(f"[SUCCESS] Task created!")
            print(f"Task ID: {task_id}")
            print()

            # Step 2: 查询任务状态
            print("=" * 70)
            print("[Step 2/3] Querying task status...")
            print(f"Task ID: {task_id}")
            print(f"Query URL: {QUERY_ENDPOINT}")
            print()

            max_attempts = 60  # 5分钟
            attempt = 0

            while attempt < max_attempts:
                attempt += 1
                print(f"Attempt {attempt}/{max_attempts}...")

                query_url = f"{QUERY_ENDPOINT}?task_id={task_id}"
                query_response = requests.get(query_url, headers=headers, timeout=10)

                if query_response.status_code == 200:
                    status_data = query_response.json()
                    # 响应是一个items数组，需要找到对应的任务
                    items = status_data.get('items', [])
                    if not items:
                        print("No items in response")
                        time.sleep(5)
                        continue

                    # 找到当前任务
                    task_info = None
                    for item in items:
                        if item.get('id') == task_id:
                            task_info = item
                            break

                    if not task_info:
                        print(f"Task {task_id} not found in response")
                        time.sleep(5)
                        continue

                    status = task_info.get('status')

                    print(f"Task Status: {status}")

                    if status == 'succeeded':
                        print()
                        print("[SUCCESS] Video generation completed!")
                        print()
                        print(f"Full Task Info: {json.dumps(task_info, indent=2, ensure_ascii=False)}")

                        # Step 3: 获取下载链接
                        print()
                        print("=" * 70)
                        print("[Step 3/3] Getting download URL...")

                        video_url = task_info.get('content', {}).get('url')
                        resolution = task_info.get('resolution')
                        duration = task_info.get('duration')
                        usage = task_info.get('usage', {})

                        print(f"Resolution: {resolution}")
                        print(f"Duration: {duration}s")
                        print(f"Tokens Used: {usage.get('total_tokens', 0)}")
                        print()

                        if video_url:
                            print(f"Video URL: {video_url}")
                            print()
                            print("[SUCCESS] Video is ready to download!")

                            # 尝试下载视频
                            output_dir = Path(__file__).parent.parent / 'output'
                            output_dir.mkdir(exist_ok=True)
                            video_path = output_dir / f"test_video_{task_id}.mp4"

                            print()
                            print(f"Downloading to: {video_path}")
                            download_response = requests.get(video_url, timeout=60)
                            if download_response.status_code == 200:
                                video_path.write_bytes(download_response.content)
                                size_mb = len(download_response.content) / 1024 / 1024
                                print(f"[SUCCESS] Downloaded! Size: {size_mb:.2f} MB")
                            else:
                                print(f"[ERROR] Download failed: {download_response.status_code}")
                        else:
                            print("[ERROR] No video URL in response")

                        break
                    elif status == 'failed':
                        print(f"[ERROR] Video generation failed!")
                        print(f"Response: {json.dumps(task_info, indent=2, ensure_ascii=False)}")
                        break
                    else:
                        print("Still processing... waiting 5 seconds")
                        time.sleep(5)
                else:
                    print(f"[ERROR] Query failed: {query_response.status_code}")
                    print(f"Response: {query_response.text}")
                    time.sleep(5)

            if attempt >= max_attempts:
                print()
                print("[TIMEOUT] Task did not complete within 5 minutes")
        else:
            print("[ERROR] No task_id in response")
    else:
        print(f"[ERROR] API returned error: {response.status_code}")
        print(f"Response: {response.text}")

except Exception as e:
    print(f"[ERROR] Exception occurred: {str(e)}")

print()
print("=" * 70)
print("Test completed")
print("=" * 70)
