#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MiniMax 音乐生成客户端（背景音乐）

- 接口：POST /v1/music_generation；纯音乐用 is_instrumental=true，只需 prompt
- 返回的 data.audio 可能是 URL 也可能是 hex，两种都兼容
- 原始响应（截断后）存到 scripts/state/raw/music_<名字>.json，便于核对
"""

import json
from pathlib import Path

import requests

import h3_client as h3

MUSIC_URL = f"{h3.BASE}/v1/music_generation"


def generate_music(prompt, out_path: Path, *, model="music-3.0", instrumental=True, lyrics=None) -> dict:
    payload = {
        "model": model,
        "prompt": prompt,
        "is_instrumental": instrumental,
        "audio_setting": {"sample_rate": 44100, "bitrate": 256000, "format": "mp3"},
        "output_format": "url",
    }
    if lyrics:
        payload["lyrics"] = lyrics
    r = requests.post(MUSIC_URL, headers=h3._headers(), json=payload, timeout=900)
    try:
        data = r.json()
    except ValueError:
        raise RuntimeError(f"音乐接口响应不是 JSON，HTTP {r.status_code}: {r.text[:200]}")

    out_path = Path(out_path)
    h3.RAW_DIR.mkdir(parents=True, exist_ok=True)
    (h3.RAW_DIR / f"music_{out_path.stem}.json").write_text(
        json.dumps(h3._shorten(data), ensure_ascii=False, indent=2), encoding="utf-8")

    base = data.get("base_resp", {})
    audio = (data.get("data") or {}).get("audio")
    if r.status_code != 200 or base.get("status_code", 0) != 0 or not audio:
        raise RuntimeError(f"音乐生成失败 HTTP {r.status_code}: {h3._shorten(data)}")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    if audio.startswith("http"):
        out_path.write_bytes(requests.get(audio, timeout=300).content)
    else:
        out_path.write_bytes(bytes.fromhex(audio))
    return data.get("extra_info", {})
