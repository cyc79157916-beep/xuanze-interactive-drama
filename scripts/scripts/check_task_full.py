#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查minimax任务状态（完整JSON）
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
MINIMAX_QUERY_ENDPOINT = os.getenv('MINIMAX_QUERY_ENDPOINT', 'https://api.minimaxi.com/v2/query/video_generation')

# 要查询的任务ID
task_id = "451538411401504"

url = f"{MINIMAX_QUERY_ENDPOINT}/{task_id}"
headers = {
    "Authorization": f"Bearer {MINIMAX_API_KEY}",
    "Content-Type": "application/json"
}

print(f"Checking task: {task_id}")
print(f"URL: {url}")
print("=" * 70)

response = requests.get(url, headers=headers)
print(f"Status Code: {response.status_code}")
print()

if response.status_code == 200:
    data = response.json()
    print("Full Response (formatted):")
    print(json.dumps(data, indent=2, ensure_ascii=False))
    print()
    print("=" * 70)
    print("Key fields:")
    print(f"  Status: {data.get('task', {}).get('status')}")
    print(f"  Model: {data.get('task', ).get('model')}")
    print(f"  Duration: {data.get('task', {}).get('duration')}s")
    print(f"  Ratio: {data.get('task', {}).get('ratio')}")

    # 查找file_id或其他下载相关字段
    task = data.get('task', {})
    print()
    print("Searching for download URL or file_id...")
    if 'file_id' in task:
        print(f"  file_id: {task['file_id']}")
    if 'video_url' in task:
        print(f"  video_url: {task['video_url']}")
    if 'output' in task:
        print(f"  output: {task['output']}")
    if 'result' in task:
        print(f"  result: {task['result']}")

    # 显示所有顶层键
    print()
    print("All task keys:")
    for key in task.keys():
        print(f"  - {key}")
else:
    print(f"Error: {response.text}")
