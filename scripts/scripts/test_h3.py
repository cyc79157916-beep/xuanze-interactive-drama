#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
minimax H3 API 测试脚本（基于官方文档）
API文档：https://platform.minimax.io/docs/api-reference/video-generation-v2-create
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

# 获取配置
MINIMAX_API_KEY = os.getenv('MINIMAX_API_KEY')
MINIMAX_H3_ENDPOINT = os.getenv('MINIMAX_H3_ENDPOINT', 'https://api.minimax.io/v2/h3_context_ir')
MINIMAX_QUERY_ENDPOINT = os.getenv('MINIMAX_QUERY_ENDPOINT', 'https://api.minimaxi.com/v2/query/video_generation')

print("=" * 70)
print("minimax H3 Video Generation API Test")
print("=" * 70)
print(f"API Key: {MINIMAX_API_KEY[:25]}...{MINIMAX_API_KEY[-15:]}")
print(f"H3 Endpoint: {MINIMAX_H3_ENDPOINT}")
print(f"Query Endpoint: {MINIMAX_QUERY_ENDPOINT}")
print("=" * 70)

def create_video_task():
    """创建H3视频生成任务"""
    print("\n[Step 1/2] Creating H3 video generation task...")
    print("Scene: Meeting room with performance chart")

    headers = {
        "Authorization": f"Bearer {MINIMAX_API_KEY}",
        "Content-Type": "application/json"
    }

    # 根据官方文档构建请求
    # 测试prompt（来自第一集镜头1）
    test_prompt = """Wide shot of modern office meeting room, rectangular conference table with 8 people sitting,
large LED screen on wall displaying performance ranking chart with red highlighting on bottom rows,
fluorescent lighting, professional serious atmosphere, cold color tone,
camera slowly dolly in from door perspective, realistic style, 4K quality"""

    payload = {
        "model": "MiniMax-H3",
        "content": [
            {
                "type": "text",
                "text": test_prompt.strip()
            }
        ],
        "duration": 8,  # 8秒视频
        "ratio": "16:9"  # 修改为ratio而不是aspect_ratio
    }

    print(f"\nPrompt (first 100 chars): {test_prompt.strip()[:100]}...")
    print(f"Duration: 8 seconds")
    print(f"Aspect Ratio: 16:9")
    print(f"\nCalling API: {MINIMAX_H3_ENDPOINT}")

    try:
        response = requests.post(
            MINIMAX_H3_ENDPOINT,
            headers=headers,
            json=payload,
            timeout=30
        )

        print(f"\nStatus Code: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            print(f"Response: {json.dumps(result, indent=2)}")

            task_id = result.get('task_id') or result.get('id')
            if task_id:
                print(f"\n[SUCCESS] Task created!")
                print(f"Task ID: {task_id}")
                return task_id
            else:
                print(f"\n[WARNING] Task created but no task_id found")
                print(f"Full response: {result}")
                return None
        else:
            print(f"\n[ERROR] API returned error: {response.status_code}")
            print(f"Response: {response.text}")
            return None

    except Exception as e:
        print(f"\n[ERROR] Request failed: {e}")
        import traceback
        traceback.print_exc()
        return None

def query_task_status(task_id):
    """查询任务状态"""
    print(f"\n[Step 2/2] Querying task status...")
    print(f"Task ID: {task_id}")

    headers = {
        "Authorization": f"Bearer {MINIMAX_API_KEY}"
    }

    query_url = f"{MINIMAX_QUERY_ENDPOINT}/{task_id}"
    print(f"Query URL: {query_url}")

    max_attempts = 20
    attempt = 0

    while attempt < max_attempts:
        attempt += 1
        print(f"\nAttempt {attempt}/{max_attempts}...")

        try:
            response = requests.get(
                query_url,
                headers=headers,
                timeout=10
            )

            print(f"Status Code: {response.status_code}")

            if response.status_code == 200:
                result = response.json()
                status = result.get('status') or result.get('state')

                print(f"Task Status: {status}")

                if status == 'Success' or status == 'completed':
                    print("\n[SUCCESS] Video generation completed!")
                    video_url = result.get('file_url') or result.get('video_url') or result.get('url')
                    if video_url:
                        print(f"Video URL: {video_url}")
                    print(f"Full result: {json.dumps(result, indent=2)}")
                    return result
                elif status == 'Failed' or status == 'failed' or status == 'error':
                    print(f"\n[ERROR] Task failed")
                    print(f"Error info: {result}")
                    return None
                else:
                    print(f"Still processing... waiting 5 seconds")
                    time.sleep(5)
            else:
                print(f"[ERROR] Query failed: {response.status_code}")
                print(f"Response: {response.text}")
                time.sleep(3)

        except Exception as e:
            print(f"[ERROR] Query request failed: {e}")
            time.sleep(3)

    print("\n[TIMEOUT] Task did not complete within time limit")
    return None

if __name__ == "__main__":
    print("\nStarting minimax H3 API test...\n")
    print("=" * 70)

    # Step 1: Create task
    task_id = create_video_task()

    if not task_id:
        print("\n[FAILED] Could not create video task")
        print("\nPossible issues:")
        print("1. API endpoint might be incorrect")
        print("2. API key might not have permission")
        print("3. Request format might need adjustment")
        print("\nPlease check:")
        print("- minimax console for correct API endpoints")
        print("- API key permissions and quota")
        print("- Official documentation: https://platform.minimax.io/docs")
        sys.exit(1)

    # Step 2: Query status
    print("\n" + "=" * 70)
    result = query_task_status(task_id)

    # Summary
    print("\n" + "=" * 70)
    print("Test Summary")
    print("=" * 70)
    if result:
        print("[SUCCESS] H3 video generation test passed!")
        print("\nYou can now proceed to generate all 54 shots for the project.")
    else:
        print("[INCOMPLETE] Task created but not completed yet")
        print(f"Task ID: {task_id}")
        print("\nYou can check the task status later in minimax console")
    print("=" * 70)
