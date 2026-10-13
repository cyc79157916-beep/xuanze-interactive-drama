#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
查询视频生成任务状态
"""

import os
import requests
import json
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
config_dir = Path(__file__).parent.parent / 'config'
env_path = config_dir / '.env'
load_dotenv(env_path)

MINIMAX_API_KEY = os.getenv('MINIMAX_API_KEY')

# 任务ID
task_id = "451541573021985"

# 测试不同的查询URL格式
query_urls = [
    f"https://api.minimaxi.com/v2/query/video_generation?task_id={task_id}",
    f"https://api.minimaxi.com/v2/query/video_generation/{task_id}",
    f"https://api.minimaxi.com/v2/video_generation/{task_id}",
    f"https://api.minimaxi.com/v1/query/video_generation?task_id={task_id}",
]

headers = {
    "Authorization": f"Bearer {MINIMAX_API_KEY}",
    "Content-Type": "application/json"
}

print("=" * 70)
print(f"Checking task: {task_id}")
print("=" * 70)
print()

for i, url in enumerate(query_urls, 1):
    print(f"[{i}/{len(query_urls)}] Trying: {url}")

    try:
        response = requests.get(url, headers=headers, timeout=10)
        print(f"  Status Code: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            print(f"  [SUCCESS]")
            print()
            print(json.dumps(data, indent=2, ensure_ascii=False))
            print()
            print("=" * 70)
            print("This is the correct URL format!")
            break
        else:
            print(f"  Response: {response.text[:200]}")
    except Exception as e:
        print(f"  [ERROR]: {str(e)}")

    print()
