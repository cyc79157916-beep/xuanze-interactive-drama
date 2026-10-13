#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 characters/<id>/ref_front.png 拼成一张带名字的角色总览图 characters/_overview.jpg"""

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
CHARS = json.loads((HERE / "shots" / "characters.json").read_text(encoding="utf-8"))["characters"]

COLS, CW, CH, LABEL_H, PAD = 5, 300, 400, 44, 12
FONT = next((p for p in ("C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf") if Path(p).exists()), None)
font = ImageFont.truetype(FONT, 24) if FONT else ImageFont.load_default()

items = [(n, HERE / "characters" / c["id"] / "ref_front.png") for n, c in CHARS.items()]
items = [(n, p) for n, p in items if p.exists()]
rows = (len(items) + COLS - 1) // COLS
sheet = Image.new("RGB", (COLS * (CW + PAD) + PAD, rows * (CH + LABEL_H + PAD) + PAD), "white")
d = ImageDraw.Draw(sheet)

for i, (name, p) in enumerate(items):
    im = Image.open(p).convert("RGB")
    scale = max(CW / im.width, CH / im.height)
    im = im.resize((int(im.width * scale), int(im.height * scale)))
    left, top = (im.width - CW) // 2, 0                     # 竖向取顶部，保证头部完整
    im = im.crop((left, top, left + CW, top + CH))
    x = PAD + (i % COLS) * (CW + PAD)
    y = PAD + (i // COLS) * (CH + LABEL_H + PAD)
    sheet.paste(im, (x, y))
    d.text((x + 6, y + CH + 6), f"{i + 1}. {name}", fill="black", font=font)

out = HERE / "characters" / "_overview.jpg"
sheet.save(out, quality=88)
print(f"{len(items)}/{len(CHARS)} 个角色 -> {out}")
