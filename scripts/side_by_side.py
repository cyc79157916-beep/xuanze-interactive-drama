#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把视频帧和图片并排拼成一张对比图（看锁脸、新旧版对比）。

  python side_by_side.py 输出.jpg 素材[@秒] ... [--labels 名1,名2,...] [--height 432]

素材可以是图片（如脸模 ref_front.png）或视频；视频不写 @秒 时取中间帧。
OpenCV 打不开中文路径：图片用 np.fromfile + imdecode 读，视频切到所在目录用文件名读，结果用 imencode 写。
"""

import argparse
import os
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8")
FONT = "C:/Windows/Fonts/msyh.ttc"


def load(item):
    path, _, sec = item.partition("@")
    p = Path(path).resolve()
    if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
        return cv2.imdecode(np.fromfile(str(p), np.uint8), cv2.IMREAD_COLOR)
    cwd = os.getcwd()
    os.chdir(p.parent)
    try:
        cap = cv2.VideoCapture(p.name)
        if not cap.isOpened():
            raise SystemExit(f"打不开视频: {p}")
        fps, total = cap.get(cv2.CAP_PROP_FPS), int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        idx = min(int(float(sec) * fps), total - 1) if sec else total // 2
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, frame = cap.read()
        cap.release()
    finally:
        os.chdir(cwd)
    if not ok:
        raise SystemExit(f"读不到帧: {item}")
    return frame


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("items", nargs="+")
    ap.add_argument("--labels", default="")
    ap.add_argument("--height", type=int, default=432)
    a = ap.parse_args()
    labels = a.labels.split(",") if a.labels else [Path(i.partition("@")[0]).name + (f" @{i.partition('@')[2]}s" if "@" in i else "") for i in a.items]

    tiles = []
    font = ImageFont.truetype(FONT, 22)
    for item, label in zip(a.items, labels):
        img = load(item)
        h, w = img.shape[:2]
        img = cv2.resize(img, (int(w * a.height / h), a.height), interpolation=cv2.INTER_AREA)
        pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        d = ImageDraw.Draw(pil)
        d.rectangle((0, 0, int(d.textlength(label, font=font)) + 16, 34), fill=(0, 0, 0))
        d.text((8, 3), label, font=font, fill=(255, 255, 255))
        tiles.append(cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR))
    gap = np.full((a.height, 6, 3), 255, np.uint8)
    row = tiles[0]
    for t in tiles[1:]:
        row = np.hstack([row, gap, t])
    out = Path(a.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(cv2.imencode(".jpg", row, [cv2.IMWRITE_JPEG_QUALITY, 90])[1].tobytes())
    print(f"-> {out}  ({row.shape[1]}x{row.shape[0]})")


if __name__ == "__main__":
    main()
