#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从视频均匀抽帧并打印视频规格。用法: python extract_frames.py 视频路径 [帧数]
输出到视频所在目录的 _frames/ 下。
注意：OpenCV 在 Windows 上打不开含中文的路径，所以切到视频目录、用 ASCII 相对文件名读取；
写图片用 imencode + Python 写文件，同样绕开中文路径。"""

import os
import sys
from pathlib import Path

import cv2

sys.stdout.reconfigure(encoding="utf-8")

src = Path(sys.argv[1]).resolve()
arg = sys.argv[2] if len(sys.argv) > 2 else "3"   # 整数=均匀抽 N 帧；"2.0,4.5"=按秒抽指定时间点

os.chdir(src.parent)
cap = cv2.VideoCapture(src.name)
if not cap.isOpened():
    raise SystemExit(f"打不开视频: {src}")

total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
fps = cap.get(cv2.CAP_PROP_FPS)
w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
print(f"{src.name}: {w}x{h}, {fps:.1f}fps, {total}帧, {total / fps:.2f}秒")

if "," in arg or "." in arg:
    idx = [min(total - 1, round(float(x) * fps)) for x in arg.split(",")]
else:
    n = int(arg)
    idx = [round(i * (total - 1) / (n - 1)) for i in range(n)] if n > 1 else [0]
out_dir = src.parent / "_frames"
out_dir.mkdir(exist_ok=True)
for k, i in enumerate(idx):
    cap.set(cv2.CAP_PROP_POS_FRAMES, i)
    ok, frame = cap.read()
    if not ok:
        print(f"第{i}帧读取失败")
        continue
    ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 92])
    p = out_dir / f"{src.stem}_f{k + 1}.jpg"
    p.write_bytes(buf.tobytes())
    print(f"  帧{i} ({i / fps:.1f}s) -> {p}")
cap.release()
