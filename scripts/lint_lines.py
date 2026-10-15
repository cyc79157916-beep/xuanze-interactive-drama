#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
台词时长预检：在花钱生成视频之前，用 TTS 把整集台词合成一遍，量真实时长，
检查每个镜头的台词能不能装进镜头时长。TTS 按字符计费，整集只需几十元以内；视频每镜约 16 万 token。

数据来源：shots/episode{N}.json 里每个镜头的 lines（蒙太奇的 fragments 取自已有台词，不检查）。
音色见 shots/voices.json；音频缓存在 output/audio/lint/，时长缓存在 scripts/state/lint_cache.json，
重复运行不会重复计费（post 时间线也直接用这里的音频）。

  python lint_lines.py                跑第一集
  python lint_lines.py --episode 2    跑第二集
"""

import argparse
import json
import sys
from pathlib import Path

import h3_client as h3
import tts_client

sys.stdout.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent

SHOT_SEC = 5.0
LEAD_IN = 0.3      # 台词不要卡在镜头第一帧开口
TAIL = 0.2         # 留一点尾部余量
GAP = 0.35         # 同一镜头里换人说话的停顿
# 可用时长 = 镜头 duration - LEAD_IN - TAIL，5 秒镜头为 4.5 秒
# 音色见 shots/voices.json（tts_client.voice_for）

def load_rows(episode):
    """[(镜头号, 可用秒数, [(说话人, 说明, 文本, 情绪)])]，只保留有台词的镜头"""
    shots = json.loads((HERE / "shots" / f"episode{episode}.json").read_text(encoding="utf-8"))
    rows = []
    for s in shots:
        raw = s.get("lines") or []
        # 带 when 的是互斥的变体台词（按观众之前的选择只播其中一句）：每种变体各自和公共台词排一遍，取最长的
        keys = []
        for l in raw:
            k = json.dumps(l["when"], sort_keys=True, ensure_ascii=False) if l.get("when") else None
            if k and k not in keys:
                keys.append(k)
        variants = [None] if not keys else keys
        avail = s.get("duration", SHOT_SEC) - LEAD_IN - TAIL
        for k in variants:
            lines = [(l["who"], l.get("kind", ""), l["text"], l.get("emotion")) for l in raw
                     if not l.get("when") or json.dumps(l["when"], sort_keys=True, ensure_ascii=False) == k]
            if lines:
                rows.append((s["id"].split("_", 1)[-1] + (f"[{k}]" if k else ""), avail, lines))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", type=int, default=1)
    args = ap.parse_args()
    report, billed_chars = [], 0
    for shot, avail, lines in load_rows(args.episode):
        total, detail = 0.0, []
        for k, (who, kind, text, emotion) in enumerate(lines):
            _, sec, billed = tts_client.speak_cached(text, who, emotion)
            billed_chars += len(text) if billed else 0
            total += sec + (GAP if k else 0)
            detail.append((who, text, sec))
        report.append(dict(shot=shot, seconds=round(total, 2), available=avail, lines=detail))

    print(f"{'镜头':<6}{'台词时长':>8}{'可用':>7}  结果")
    over = []
    for r in report:
        ok = r["seconds"] <= r["available"]
        if not ok:
            over.append(r)
        print(f"{r['shot']:<6}{r['seconds']:>7.2f}s{r['available']:>6.1f}s  {'OK' if ok else '超 %.2fs' % (r['seconds'] - r['available'])}")
    print(f"\n共 {len(report)} 个有台词的镜头，超时 {len(over)} 个；本次新计费 {billed_chars} 个字符")
    for r in over:
        print(f"\n[{r['shot']}] {r['seconds']:.2f}s，需压缩 {r['seconds'] - r['available']:.2f}s")
        for who, text, sec in r["lines"]:
            print(f"   {who}（{sec:.2f}s，{len(text)}字）{text}")
    (h3.STATE_DIR / f"lint_ep{args.episode}.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
