#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""诊断：量几个区域的平均颜色，用来给屏幕叠加选抠像条件（临时脚本）"""
import os
import sys
from pathlib import Path

import cv2
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
os.chdir(Path(__file__).resolve().parent.parent / "output")
cap = cv2.VideoCapture("ep1_1-01.mp4")
fps = cap.get(cv2.CAP_PROP_FPS)

# (名称, x0, y0, x1, y1)  ——  t=2.0 秒时的位置
REGIONS = [
    ("屏幕-上左", 545, 135, 600, 165), ("屏幕-上右", 730, 135, 795, 165),
    ("屏幕-中左", 545, 195, 600, 225), ("屏幕-中右", 730, 195, 795, 225),
    ("屏幕-下左", 545, 280, 600, 300), ("屏幕-下右", 745, 280, 800, 300),
    ("经理-脸", 662, 255, 684, 282), ("经理-头发", 660, 247, 686, 254),
    ("经理-西装", 640, 300, 705, 330), ("屏幕边框", 530, 135, 534, 300),
]
for t in (0.0, 2.0, 4.9):
    cap.set(cv2.CAP_PROP_POS_FRAMES, round(t * fps))
    ok, f = cap.read()
    print(f"--- t={t}s")
    for name, x0, y0, x1, y1 in REGIONS:
        roi = f[y0:y1, x0:x1].reshape(-1, 3).astype(float)
        b, g, r = roi.mean(0)
        gray = 0.114 * b + 0.587 * g + 0.299 * r
        print(f"  {name:<8} R{r:5.0f} G{g:5.0f} B{b:5.0f}  灰度{gray:5.0f}  B-R={b - r:+4.0f}")
