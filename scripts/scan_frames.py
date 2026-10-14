#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""闪帧排查：逐帧算亮度、对比度，以及和上一帧的差异，找出 H3 生成坏帧（雪花噪点、突然变亮/变暗）的位置。

  python scan_frames.py 视频 起始秒 结束秒      逐帧打印这一段（视频路径相对 output/）
  python scan_frames.py --flags 视频 ...        整段扫描，只打印可疑的帧

判定：同一镜头内和上一帧的平均像素差 > 25，或对比度比全片中位数低 25% 以上（噪点帧的对比度会掉下去）。
实例：ep1_1-07 第一版 0.38–0.71 秒逐渐糊成雪花噪点，0.67 秒整帧噪点。
"""

import os
import sys
from pathlib import Path

import cv2
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
os.chdir(Path(__file__).resolve().parent.parent / "output")


def frames(video, a=0.0, b=1e9):
    cap = cv2.VideoCapture(video)
    if not cap.isOpened():
        raise SystemExit(f"打不开 output/{video}")
    fps = cap.get(cv2.CAP_PROP_FPS)
    start = int(a * fps)
    cap.set(cv2.CAP_PROP_POS_FRAMES, start)
    prev, i = None, start
    while i < b * fps:
        ok, fr = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32)
        yield i, i / fps, float(g.mean()), float(g.std()), float(np.abs(g - prev).mean()) if prev is not None else 0.0
        prev, i = g, i + 1


def main():
    if sys.argv[1] == "--flags":
        for video in sys.argv[2:]:
            rows = list(frames(video))
            med = float(np.median([r[3] for r in rows]))
            bad = [r for r in rows if r[4] > 25 or r[3] < med * 0.75]
            if not bad:
                print(f"{video:<22} OK（{len(rows)} 帧）")
                continue
            print(f"{video:<22} 可疑 {len(bad)} 帧：{bad[0][1]:.2f}s – {bad[-1][1]:.2f}s"
                  f"（对比度中位数 {med:.0f}，最低 {min(r[3] for r in bad):.0f}，最大跳变 {max(r[4] for r in bad):.0f}）")
        return
    video, a, b = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
    print(f"{video}   帧号    秒      亮度   对比度  跳变")
    for i, t, m, s, j in frames(video, a, b):
        print(f"{'':>14}{i:>5}  {t:6.3f}  {m:6.1f}  {s:6.1f}  {j:5.1f}{'  <<<' if j > 25 else ''}")


if __name__ == "__main__":
    main()
