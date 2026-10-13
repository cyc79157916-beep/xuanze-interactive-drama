#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
台词时长预检：在花钱生成视频之前，用 TTS 把整集台词合成一遍，量真实时长，
检查每个镜头的台词能不能装进镜头时长。TTS 按字符计费，整集只需几十元以内；视频每镜约 16 万 token。

数据来源：第一集-分镜确认稿.md 里的分镜表（“配音”一列）。
音频缓存在 output/audio/lint/，时长缓存在 scripts/state/lint_cache.json，重复运行不会重复计费。

  python lint_lines.py            跑第一集
"""

import hashlib
import json
import re
import sys
from pathlib import Path

import h3_client as h3
import tts_client

sys.stdout.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
MD = HERE.parent / "第一集-分镜确认稿.md"
CACHE_DIR = h3.OUTPUT_DIR / "audio" / "lint"
CACHE_FILE = h3.STATE_DIR / "lint_cache.json"

SHOT_SEC = 5.0
LEAD_IN = 0.3      # 台词不要卡在镜头第一帧开口
TAIL = 0.2         # 留一点尾部余量
GAP = 0.35         # 同一镜头里换人说话的停顿
AVAILABLE = SHOT_SEC - LEAD_IN - TAIL

# 初步音色（试听后会以 shots/voices.json 为准；这里时长估算与具体音色关系不大）
V = "Chinese (Mandarin)_"
VOICE = {
    "片区经理": (V + "Reliable_Executive", 1.0), "张晓婷": (V + "Gentle_Senior", 0.95),
    "李娜": ("female-yujie", 1.0), "老公": (V + "Southern_Young_Man", 0.98),
    "婆婆": (V + "Kind-hearted_Elder", 0.9), "王姐": (V + "Kind-hearted_Antie", 1.0),
    "小王": (V + "Unrestrained_Young_Man", 1.05), "旁白": (V + "Radio_Host", 0.9),
}
DEFAULT = VOICE["旁白"]

ROW = re.compile(r"^\|\s*(\d-\d\d)\s*\|(.*)\|(.*)\|(.*)\|\s*$")
TAG = re.compile(r"（([^）]+)）")


def parse_audio(cell):
    """把“配音”单元格拆成 [(说话人, 说明, 文本)]；没有说话人标注的是音效/环境声，返回 []"""
    parts = TAG.split(cell.strip())
    lines = []
    for i in range(1, len(parts), 2):
        who, _, kind = parts[i].partition("·")
        text = parts[i + 1].strip()
        if text:
            lines.append((who, kind, text))
    return lines


def load_cache():
    return json.loads(CACHE_FILE.read_text(encoding="utf-8")) if CACHE_FILE.exists() else {}


def speak(text, who, cache):
    """返回该句时长（秒）；命中缓存不再计费"""
    voice, speed = VOICE.get(who, DEFAULT)
    key = hashlib.sha1(f"{voice}|{speed}|{text}".encode("utf-8")).hexdigest()[:16]
    if key in cache:
        return cache[key], False
    info = tts_client.synthesize(text, voice, CACHE_DIR / f"{key}.mp3", speed=speed)
    cache[key] = info["audio_length"] / 1000.0
    h3.STATE_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_FILE.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    return cache[key], True


def main():
    cache = load_cache()
    rows = []
    for line in MD.read_text(encoding="utf-8").splitlines():
        m = ROW.match(line)
        if m:
            rows.append((m.group(1), m.group(3).strip()))
    report, billed_chars = [], 0
    for shot, cell in rows:
        if "台词碎片叠加" in cell:
            continue
        lines = parse_audio(cell)
        if not lines:
            continue
        total, detail = 0.0, []
        for k, (who, kind, text) in enumerate(lines):
            sec, billed = speak(text, who, cache)
            billed_chars += len(text) if billed else 0
            total += sec + (GAP if k else 0)
            detail.append((who, text, sec))
        report.append(dict(shot=shot, seconds=round(total, 2), lines=detail))

    print(f"{'镜头':<6}{'台词时长':>8}{'可用':>7}  结果")
    over = []
    for r in report:
        ok = r["seconds"] <= AVAILABLE
        if not ok:
            over.append(r)
        print(f"{r['shot']:<6}{r['seconds']:>7.2f}s{AVAILABLE:>6.1f}s  {'OK' if ok else '超 %.2fs' % (r['seconds'] - AVAILABLE)}")
    print(f"\n共 {len(report)} 个有台词的镜头，超时 {len(over)} 个；本次新计费 {billed_chars} 个字符")
    for r in over:
        print(f"\n[{r['shot']}] {r['seconds']:.2f}s，需压缩 {r['seconds'] - AVAILABLE:.2f}s")
        for who, text, sec in r["lines"]:
            print(f"   {who}（{sec:.2f}s，{len(text)}字）{text}")
    (h3.STATE_DIR / "lint_ep1.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
