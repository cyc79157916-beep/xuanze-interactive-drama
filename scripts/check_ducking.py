#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""核对背景乐是否在人声处被压低：读 _post_tmp/bgm_ducked.wav，按 0.25 秒窗口打印电平，并对比说话窗/非说话窗"""
import sys
import wave
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
p = Path(__file__).resolve().parent.parent / "output" / "_post_tmp" / "bgm_ducked.wav"
with wave.open(str(p), "rb") as w:
    sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
    x = np.frombuffer(w.readframes(n), dtype="<i2").astype(np.float32) / 32768
x = x.reshape(-1, ch).mean(axis=1)

win = int(sr * 0.25)
db = [20 * np.log10(np.sqrt(np.mean(x[i:i + win] ** 2)) + 1e-9) for i in range(0, len(x) - win, win)]
print("背景乐(压低后)每 0.25s 电平 dB：")
print(" ".join(f"{d:4.0f}" for d in db))

# 说话时段（来自 post_demo.json）：片段1 0.6~4.67s；片段2 5.17+0.3~5.17+3.47；片段3 10.34+0.3~10.34+2.9
speech = [(0.6, 4.67), (5.47, 8.64), (10.64, 13.24)]
mask = np.zeros(len(db), bool)
for a, b in speech:
    mask[int(a / 0.25):int(b / 0.25)] = True
print(f"\n说话窗平均 {np.mean(np.array(db)[mask]):.1f} dB    非说话窗平均 {np.mean(np.array(db)[~mask & (np.arange(len(db)) > 8)]):.1f} dB")
