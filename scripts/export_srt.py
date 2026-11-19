#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
时间线 JSON → SRT 字幕（全局时间轴，审片/归档用）

  python export_srt.py shots/post_ep1_seg4.json   → output/subtitles/ep1_seg4.srt

每段时长用 build_timeline.clip_seconds 实测（含 trim/hold），逐段累加成全局时间轴；
字幕文本前加样式标记（【内心】【旁白】等），dialogue/place 不加
"""

import json
import sys
from pathlib import Path

import build_timeline as bt
import h3_client as h3

sys.stdout.reconfigure(encoding="utf-8")

TAG = {"inner": "【内心】", "narration": "【旁白】", "title": "【标题】",
       "card": "【卡片】", "list": "【清单】", "law": "【法条】"}


def srt_ts(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def main():
    spec_path = Path(sys.argv[1]).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    entries, t = [], 0.0
    for clip in spec["clips"]:
        dur = bt.clip_seconds(clip["video"], clip.get("trim", 0), clip.get("cut", 0)) + clip.get("hold", 0)
        for s in clip.get("subtitles", []):
            a, b = t + s["start"], t + min(s["end"], dur)
            if b > a:
                entries.append((a, b, TAG.get(s.get("style"), "") + s["text"]))
        t += dur
    entries.sort()
    name = spec_path.stem
    name = name[5:] if name.startswith("post_") else name
    dst = h3.OUTPUT_DIR / "subtitles" / f"{name}.srt"
    dst.parent.mkdir(parents=True, exist_ok=True)
    body = "".join(f"{i}\n{srt_ts(a)} --> {srt_ts(b)}\n{text}\n\n"
                   for i, (a, b, text) in enumerate(entries, 1))
    dst.write_text(body, encoding="utf-8")
    print(f"{len(entries)} 条字幕，总时长 {t:.1f}s -> {dst}")


if __name__ == "__main__":
    main()
