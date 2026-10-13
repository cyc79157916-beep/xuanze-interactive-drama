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

# 加载环境变量
config_dir = Path(__file__).parent / 'config'
env_path = config_dir / '.env'
load_dotenv(env_path)

# 获取配置
MINIMAX_API_KEY = os.getenv('MINIMAX_API_KEY')
MINIMAX_H3_ENDPOINT = os.getenv('MINIMAX_H3_ENDPOINT', 'https://api.minimaxi.com/v1/video_generation')
MINIMAX_TTS_ENDPOINT = os.getenv('MINIMAX_TTS_ENDPOINT', 'https://api.minimaxi.com/v1/t2a_v2')

print("=" * 60)
print("minimax API Test")
print("=" * 60)
print(f"API Key: {MINIMAX_API_KEY[:20]}...{MINIMAX_API_KEY[-10:]}")
print(f"H3 Endpoint: {MINIMAX_H3_ENDPOINT}")
print(f"TTS Endpoint: {MINIMAX_TTS_ENDPOINT}")
print("=" * 60)

def test_h3_generation():
    """Test H3 video generation"""
    print("\n[Test 1/2] Testing H3 Video Generation...")
    print("Generating test shot: Meeting room scene")

    headers = {
        "Authorization": f"Bearer {MINIMAX_API_KEY}",
        "Content-Type": "application/json"
    }

    # Test prompt from Episode 1, Shot 1
    test_prompt = """Wide shot of modern office meeting room, rectangular conference table with 8 people sitting,
large LED screen on wall displaying performance ranking chart with red highlighting on bottom rows,
fluorescent lighting, professional serious atmosphere, cold color tone,
camera slowly dolly in from door perspective, realistic style, 4K quality"""

    payload = {
        "model": "video-01",
        "prompt": test_prompt.strip(),
        "duration": 8,
        "aspect_ratio": "16:9"
    }

    print(f"\nPrompt: {test_prompt.strip()[:80]}...")
    print(f"Calling API: {MINIMAX_H3_ENDPOINT}")

    try:
        response = requests.post(
            MINIMAX_H3_ENDPOINT,
            headers=headers,
            json=payload,
            timeout=60
        )

        print(f"\nStatus Code: {response.status_code}")
        print(f"Response: {response.text[:500]}")

        if response.status_code == 200:
            result = response.json()
            print("\n[OK] H3 Video Generation API call successful")
            return result
        else:
            print(f"\n[ERROR] API returned error: {response.status_code}")
            print(f"Error message: {response.text}")
            return None

    except Exception as e:
        print(f"\n[ERROR] Request failed: {e}")
        return None

def test_tts_generation():
    """Test TTS audio generation"""
    print("\n[Test 2/2] Testing TTS Audio Generation...")

    headers = {
        "Authorization": f"Bearer {MINIMAX_API_KEY}",
        "Content-Type": "application/json"
    }

    test_text = "Test audio generation"

    payload = {
        "model": "speech-01",
        "text": test_text,
        "voice_id": "male_serious"
    }

    print(f"Text: {test_text}")
    print(f"Calling API: {MINIMAX_TTS_ENDPOINT}")

    try:
        response = requests.post(
            MINIMAX_TTS_ENDPOINT,
            headers=headers,
            json=payload,
            timeout=30
        )

        print(f"\nStatus Code: {response.status_code}")

        if response.status_code == 200:
            print("\n[OK] TTS API call successful")
            return True
        else:
            print(f"\n[ERROR] API returned error: {response.status_code}")
            print(f"Error message: {response.text}")
            return False

    except Exception as e:
        print(f"\n[ERROR] Request failed: {e}")
        return False

if __name__ == "__main__":
    print("\nStarting API tests...\n")

    # Test H3 video generation
    print("=" * 60)
    h3_result = test_h3_generation()

    # Test TTS
    print("\n" + "=" * 60)
    tts_result = test_tts_generation()

    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    print(f"H3 Video Generation: {'OK' if h3_result else 'FAILED'}")
    print(f"TTS Audio: {'OK' if tts_result else 'FAILED'}")
    print("=" * 60)

    print("\nNote:")
    print("If API calls fail, we may need to:")
    print("1. Check minimax official API documentation")
    print("2. Adjust endpoint URLs and parameters")
    print("3. Verify API key permissions and quota")
