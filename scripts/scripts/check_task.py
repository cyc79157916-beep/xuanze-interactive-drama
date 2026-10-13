#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查minimax任务状态
"""

import os
import requests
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
print()

response = requests.get(url, headers=headers)
print(f"Status Code: {response.status_code}")
print(f"Response: {response.text}")
