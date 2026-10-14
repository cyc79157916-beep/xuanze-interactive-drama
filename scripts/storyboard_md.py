#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 episode{N}.json 里某一段的镜头写回 第一集-分镜脚本.md 的分镜表（JSON 是唯一数据源，md 只给人看）。

  python storyboard_md.py --segment 4

按镜头号替换 md 里已有的同号行；台词、语气、音效、字幕叠加、音画同出/场景参考标记都从 JSON 生成。
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
LOOK = {"cool": "冷白", "warm": "暖黄", "neutral": "日光", "night": "夜"}


def row(s):
    tags = []
    if s.get("native_audio"):
        tags.append("音画同出" + ("·动作声" if s.get("native_sfx") else ""))
    if s.get("scene_refs"):
        tags.append("场景参考：" + "、".join(r["from"].split("_", 1)[1].replace(".mp4", "") for r in s["scene_refs"]))
    pic = s.get("scene", "") + (f"（{LOOK[s['look']]}）" if s.get("look") in LOOK else "") + "".join(f"**〔{t}〕**" for t in tags)
    say = []
    for l in s.get("lines") or []:
        say.append(f"（{l['who']}" + (f"·{l['kind']}" if l.get("kind") else "") + f"）{l['text']}")
        if l.get("tone"):
            say.append("语气：" + l["tone"])
        elif l.get("kind") == "内心" and l.get("emotion"):
            say.append(f"情绪：{l['emotion']}（后期配音）")
    if s.get("audio"):
        say.append(f"〔{re.sub(r'@[0-9.]+', '', s['audio'])}〕")
    sub = (["字幕：" + s["subtitle"]] if s.get("subtitle") else []) + (["叠加：" + s["overlay"]] if s.get("overlay") else [])
    if s.get("reuse"):
        sub.append("复用：" + "、".join(r.split("_", 1)[1] for r in s["reuse"]))
    cam = s.get("camera", "后期") + (f"（{s['duration']} 秒）" if s.get("duration", 5) != 5 else "")
    return (f"| {s['id'].split('_', 1)[1]} | {s['time']} | {cam} | {pic} | {'<br>'.join(say) or '—'} | "
            f"{'<br>'.join(sub) or '—'} | {'、'.join(s.get('characters') or []) or '—'} |")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", type=int, default=1)
    ap.add_argument("--segment", type=int, required=True)
    a = ap.parse_args()
    shots = [s for s in json.loads((ROOT / "scripts" / "shots" / f"episode{a.episode}.json").read_text(encoding="utf-8"))
             if s.get("segment") == a.segment]
    md = ROOT / "第一集-分镜脚本.md"
    text = md.read_text(encoding="utf-8")
    n = 0
    for s in shots:
        sid = s["id"].split("_", 1)[1]
        pat = re.compile(rf"^\| {re.escape(sid)} \|.*$", re.M)
        if not pat.search(text):
            print(f"md 里没有 {sid} 这一行，跳过")
            continue
        text = pat.sub(lambda _: row(s), text, count=1)
        n += 1
    md.write_text(text, encoding="utf-8")
    print(f"段 {a.segment}：更新 {n} 行 -> {md.name}")


if __name__ == "__main__":
    main()
