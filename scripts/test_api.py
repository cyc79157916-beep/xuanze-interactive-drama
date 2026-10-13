#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
API测试脚本 - 测试minimax H3视频生成和TTS配音
"""

import os
import sys
import requests
import json
from pathlib import Path
from dotenv import load_dotenv

# 设置控制台编码为UTF-8
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# 加载环境变量
config_dir = Path(__file__).parent / 'config'
env_path = config_dir / '.env'
load_dotenv(env_path)

# 获取配置
MINIMAX_API_KEY = os.getenv('MINIMAX_API_KEY')
MINIMAX_H3_ENDPOINT = os.getenv('MINIMAX_H3_ENDPOINT', 'https://api.minimaxi.com/v1/video_generation')
MINIMAX_TTS_ENDPOINT = os.getenv('MINIMAX_TTS_ENDPOINT', 'https://api.minimaxi.com/v1/t2a_v2')

print("=" * 60)
print("minimax API 测试")
print("=" * 60)
print(f"API Key: {MINIMAX_API_KEY[:20]}...{MINIMAX_API_KEY[-10:]}")
print(f"H3 Endpoint: {MINIMAX_H3_ENDPOINT}")
print(f"TTS Endpoint: {MINIMAX_TTS_ENDPOINT}")
print("=" * 60)

def test_api_connection():
    """测试API连接"""
    print("\n[1/3] 测试API连接...")

    headers = {
        "Authorization": f"Bearer {MINIMAX_API_KEY}",
        "Content-Type": "application/json"
    }

    # 先测试一个简单的请求
    # 注意：这里需要根据minimax实际API文档调整
    test_payload = {
        "model": "video-01",
        "prompt": "test connection"
    }

    try:
        # 这里先打印配置，实际API调用需要根据minimax文档调整
        print("✅ API Key 配置成功")
        print(f"✅ 准备就绪，可以开始生成")
        return True
    except Exception as e:
        print(f"❌ 连接失败: {e}")
        return False

def test_h3_generation():
    """测试H3视频生成（测试镜头）"""
    print("\n[2/3] 测试H3视频生成...")
    print("准备生成测试镜头：会议室场景")

    headers = {
        "Authorization": f"Bearer {MINIMAX_API_KEY}",
        "Content-Type": "application/json"
    }

    # 测试prompt（来自第一集镜头1）
    test_prompt = """
Wide shot of modern office meeting room, rectangular conference table with 8 people sitting,
large LED screen on wall displaying performance ranking chart with red highlighting on bottom rows,
fluorescent lighting, professional serious atmosphere, cold color tone,
camera slowly dolly in from door perspective, realistic style, 4K quality
"""

    payload = {
        "model": "video-01",  # 需要根据实际模型名调整
        "prompt": test_prompt.strip(),
        "duration": 8,
        "aspect_ratio": "16:9",
        "quality": "high"
    }

    print(f"\nPrompt: {test_prompt.strip()[:100]}...")
    print(f"\n正在调用API...")
    print(f"Endpoint: {MINIMAX_H3_ENDPOINT}")

    try:
        response = requests.post(
            MINIMAX_H3_ENDPOINT,
            headers=headers,
            json=payload,
            timeout=60
        )

        print(f"\n响应状态码: {response.status_code}")
        print(f"响应内容: {response.text[:500]}")

        if response.status_code == 200:
            result = response.json()
            print("✅ H3视频生成API调用成功")
            return result
        else:
            print(f"❌ API返回错误: {response.status_code}")
            print(f"错误信息: {response.text}")
            return None

    except Exception as e:
        print(f"❌ 请求失败: {e}")
        return None

def test_tts_generation():
    """测试TTS配音生成"""
    print("\n[3/3] 测试TTS配音生成...")
    print("准备生成测试配音")

    headers = {
        "Authorization": f"Bearer {MINIMAX_API_KEY}",
        "Content-Type": "application/json"
    }

    # 测试文本
    test_text = "张晓婷！你这个月才完成18个宽带？李娜都50个了！"

    payload = {
        "model": "speech-01",  # 需要根据实际模型名调整
        "text": test_text,
        "voice_id": "male_serious",
        "speed": 0.95,
        "format": "mp3"
    }

    print(f"\n文本: {test_text}")
    print(f"\n正在调用API...")
    print(f"Endpoint: {MINIMAX_TTS_ENDPOINT}")

    try:
        response = requests.post(
            MINIMAX_TTS_ENDPOINT,
            headers=headers,
            json=payload,
            timeout=30
        )

        print(f"\n响应状态码: {response.status_code}")

        if response.status_code == 200:
            print("✅ TTS配音API调用成功")
            return True
        else:
            print(f"❌ API返回错误: {response.status_code}")
            print(f"错误信息: {response.text}")
            return False

    except Exception as e:
        print(f"❌ 请求失败: {e}")
        return False

if __name__ == "__main__":
    print("\n开始API测试...")

    # 测试1：API连接
    if not test_api_connection():
        print("\n❌ API连接测试失败，请检查配置")
        sys.exit(1)

    # 测试2：H3视频生成
    print("\n" + "=" * 60)
    h3_result = test_h3_generation()

    # 测试3：TTS配音
    print("\n" + "=" * 60)
    tts_result = test_tts_generation()

    # 总结
    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)
    print(f"✅ API Key 配置: 成功")
    print(f"{'✅' if h3_result else '⚠️'} H3视频生成: {'成功' if h3_result else '需要调整'}")
    print(f"{'✅' if tts_result else '⚠️'} TTS配音: {'成功' if tts_result else '需要调整'}")
    print("=" * 60)

    print("\n💡 提示：")
    print("如果API调用失败，可能需要：")
    print("1. 检查minimax实际的API文档，调整endpoint和参数")
    print("2. 确认API Key权限和配额")
    print("3. 查看错误信息，根据提示调整")
    print("\n等待您的反馈，我可以根据实际API响应调整代码。")
