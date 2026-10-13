#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MiniMax 语音合成（TTS）客户端

- 接口：POST /v1/t2a_v2（同步，output_format=hex），音色查询：POST /v1/get_voice
- 复用 h3_client 的鉴权与域名，Key 只从 scripts/config/.env 读取
"""

import json
import time
from pathlib import Path

import requests

import h3_client as h3

TTS_URL = f"{h3.BASE}/v1/t2a_v2"
VOICE_URL = f"{h3.BASE}/v1/get_voice"
TTS_MODEL = "speech-2.8-hd"
VOICES_FILE = h3.STATE_DIR / "voices.json"


def list_voices(voice_type="system", refresh=False) -> dict:
    """查询账号可用音色（不计费），结果缓存到 state/voices.json"""
    if VOICES_FILE.exists() and not refresh:
        return json.loads(VOICES_FILE.read_text(encoding="utf-8"))
    r = requests.post(VOICE_URL, headers=h3._headers(), json={"voice_type": voice_type}, timeout=60)
    data = r.json()
    base = data.get("base_resp", {})
    if r.status_code != 200 or base.get("status_code", 0) != 0:
        raise RuntimeError(f"查询音色失败 HTTP {r.status_code}: {h3._shorten(data)}")
    h3.STATE_DIR.mkdir(parents=True, exist_ok=True)
    VOICES_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return data


def synthesize(text, voice_id, out_path: Path, *, speed=1.0, vol=1.0, pitch=0,
               emotion=None, model=TTS_MODEL) -> dict:
    """合成一段语音写入 out_path（mp3），返回 extra_info（时长、字数等）"""
    voice = {"voice_id": voice_id, "speed": speed, "vol": vol, "pitch": pitch}
    if emotion:
        voice["emotion"] = emotion
    payload = {
        "model": model,
        "text": text,
        "stream": False,
        "output_format": "hex",
        "voice_setting": voice,
        "audio_setting": {"sample_rate": 32000, "bitrate": 128000, "format": "mp3", "channel": 1},
    }
    for attempt in range(6):
        r = requests.post(TTS_URL, headers=h3._headers(), json=payload, timeout=120)
        try:
            data = r.json()
        except ValueError:
            raise RuntimeError(f"TTS 响应不是 JSON，HTTP {r.status_code}: {r.text[:200]}")
        base = data.get("base_resp", {})
        if base.get("status_code") == 1002 and attempt < 5:      # 每分钟请求数超限：退避后重试，不算失败
            time.sleep(12 * (attempt + 1))
            continue
        break
    audio_hex = (data.get("data") or {}).get("audio")
    if r.status_code != 200 or base.get("status_code", 0) != 0 or not audio_hex:
        raise RuntimeError(f"TTS 失败 HTTP {r.status_code}: {h3._shorten(data)}")
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(bytes.fromhex(audio_hex))
    return data.get("extra_info", {})
