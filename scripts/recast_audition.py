#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""单个角色换音色的试听页：几个候选音色读同一句台词（带情绪），生成内嵌音频的网页。

  python recast_audition.py 角色 "台词" 情绪 输出名 候选1 候选2 ...
  候选写法：voice_id[,speed[,pitch]]，例如 "Chinese (Mandarin)_Southern_Young_Man,0.95,-1"

输出 output/audio/audition/<输出名>.html；音频存在同目录，已合成过的不再计费。
现用音色（shots/voices.json）自动放在最后一个作对比。
"""

import base64
import hashlib
import html
import sys
from pathlib import Path

import h3_client as h3
import tts_client

sys.stdout.reconfigure(encoding="utf-8")
OUT = h3.OUTPUT_DIR / "audio" / "audition"


def main():
    who, text, emotion, name, *cands = sys.argv[1:]
    names = {v["voice_id"]: v["voice_name"] for v in tts_client.list_voices().get("system_voice", [])}
    cur = tts_client.voice_for(who)
    opts = []
    for c in cands:
        vid, *rest = c.split(",")
        opts.append((vid, float(rest[0]) if rest else 1.0, int(rest[1]) if len(rest) > 1 else 0, ""))
    opts.append((cur[0], cur[1], cur[2], "（现在用的）"))
    OUT.mkdir(parents=True, exist_ok=True)
    rows, billed = [], 0
    for k, (vid, speed, pitch, note) in enumerate(opts):
        key = hashlib.sha1(f"{vid}|{speed}|{pitch}|{emotion}|{text}".encode("utf-8")).hexdigest()[:12]
        path = OUT / f"{name}_{key}.mp3"
        if not path.exists():
            tts_client.synthesize(text, vid, path, speed=speed, pitch=pitch, emotion=emotion)
            billed += len(text)
        b64 = base64.b64encode(path.read_bytes()).decode()
        label = f"{'ABCDEFGH'[k]} {names.get(vid, vid)}{note}"
        rows.append(f'<tr><td><b>{html.escape(label)}</b><br><small>{html.escape(vid)}　语速 {speed}'
                    f'{"　音调 %+d" % pitch if pitch else ""}</small></td>'
                    f'<td><audio controls preload="none" src="data:audio/mpeg;base64,{b64}"></audio></td></tr>')
    page = (f'<!doctype html><meta charset="utf-8"><title>{html.escape(who)} 换音色试听</title>'
            '<style>body{font-family:"Microsoft YaHei";margin:24px;max-width:900px}td{padding:10px;border-bottom:1px solid #ddd}</style>'
            f'<h2>{html.escape(who)} 换音色试听</h2><p>台词：“{html.escape(text)}”（情绪：{html.escape(emotion)}）</p>'
            f'<table>{"".join(rows)}</table>')
    dst = OUT / f"{name}.html"
    dst.write_text(page, encoding="utf-8")
    print(f"{len(opts)} 个候选，新计费 {billed} 个字符 -> {dst}")


if __name__ == "__main__":
    main()
