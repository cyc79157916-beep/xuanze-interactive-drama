#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""调色效果对比：多个来源不同的片段，调色前后的亮度/饱和度/色温离散程度，并生成对比图"""

import os
import sys
from pathlib import Path

import cv2
import numpy as np

import grade

sys.stdout.reconfigure(encoding="utf-8")
os.chdir(Path(__file__).resolve().parent.parent / "output")

CLIPS = sys.argv[1:] or ["ep1_1-01.mp4", "ep1_shot_001_office_exterior.mp4",
                         "ep1_shot_002_meeting_room_wide.mp4", "ep1_shot_003_leader_speaking.mp4"]
LOOK = os.environ.get("LOOK", "neutral")


def sample(name, n=6):
    cap = cv2.VideoCapture(name)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    frames = []
    for i in np.linspace(0, total - 1, n).astype(int):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
        ok, f = cap.read()
        if ok:
            frames.append(f)
    cap.release()
    return frames


def thumb(img, w=480):
    return cv2.resize(img, (w, int(img.shape[0] * w / img.shape[1])), interpolation=cv2.INTER_AREA)


rows, before, after = [], [], []
for name in CLIPS:
    fr = sample(name)
    g = grade.Grader(fr, look=LOOK)
    graded = [g(f, i) for i, f in enumerate(fr)]
    b, a = grade.stats(fr), grade.stats(graded)
    before.append(b[1:]); after.append(a[1:])
    print(f"{name[:36]:<36} {fr[0].shape[1]}x{fr[0].shape[0]}  亮度 {b[1]:5.1f}→{a[1]:5.1f}  饱和度 {b[2]:5.1f}→{a[2]:5.1f}"
          f"  色温(B-R) {b[3]:+5.1f}→{a[3]:+5.1f}  [增益 B{g.gain[0]:.2f} G{g.gain[1]:.2f} R{g.gain[2]:.2f} 伽马 {g.gamma:.2f} 饱和×{g.sat:.2f}]")
    mid = len(fr) // 2
    rows.append(np.hstack([thumb(fr[mid]), thumb(graded[mid])]))

b, a = np.array(before), np.array(after)
print("\n片段之间的离散程度（标准差，越小越统一）：")
for k, label in enumerate(["亮度", "饱和度", "色温(B-R)"], start=0):
    print(f"  {label:<10} 调色前 {b[:, k].std():6.2f}   调色后 {a[:, k].std():6.2f}")

H = min(r.shape[0] for r in rows)
sheet = np.vstack([r[:H] for r in rows])
cv2.putText(sheet, "", (0, 0), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 1)
ok, buf = cv2.imencode(".jpg", sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])
Path("_frames").mkdir(exist_ok=True)
Path("_frames/grade_compare.jpg").write_bytes(buf.tobytes())
print("\n对比图（左=调色前，右=调色后）-> output/_frames/grade_compare.jpg")
