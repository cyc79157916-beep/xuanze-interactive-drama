#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""音画同步体检：按播放器的方式顺序解码成片音频，找出每句配音实际落在第几秒，和字幕起点对比。

  python check_sync.py shots/post_ep1_pilot.json [--tol 0.1]

做法：把每句配音的音量包络，在成片音频里预期位置前后 1.5 秒内滑动做互相关，相关最高的位置就是它实际播放的时刻。
只看配音（audio/lint/ 下的台词），音效和背景乐不参与。返回码：全部同步为 0，否则为 1。
"""

import argparse
import json
import os
import subprocess
import sys
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
SR = 16000
HOP = 0.01          # 包络分辨率 10 ms
SEARCH = 1.5        # 在预期位置前后搜索的范围（秒）


def decode(path):
    """顺序解码为 16k 单声道（不按时间戳对齐，播放器听到的就是这个）"""
    tmp = "_sync_tmp.wav"
    subprocess.run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", path, "-vn",
                    "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", tmp], check=True)
    with wave.open(tmp) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    os.remove(tmp)
    return x


def envelope(x):
    n = int(SR * HOP)
    x = x[: len(x) // n * n].reshape(-1, n)
    return np.sqrt((x ** 2).mean(axis=1))


def locate(mix_env, line_env, expect):
    """返回 (实际起点秒, 相关系数)"""
    lo = max(int((expect - SEARCH) / HOP), 0)
    hi = min(int((expect + SEARCH) / HOP), len(mix_env) - len(line_env))
    best, best_lag = -1.0, lo
    b = line_env - line_env.mean()
    for lag in range(lo, hi + 1):
        a = mix_env[lag:lag + len(line_env)]
        a = a - a.mean()
        r = float((a * b).sum() / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))
        if r > best:
            best, best_lag = r, lag
    return best_lag * HOP, best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("timeline")
    ap.add_argument("--tol", type=float, default=0.1)
    a = ap.parse_args()
    spec = json.loads(Path(a.timeline).resolve().read_text(encoding="utf-8"))
    os.chdir(ROOT / "output")

    mix = envelope(decode(spec["out"]))
    print(f"成片音频顺序解码长度 {len(mix) * HOP:.2f}s")

    t0, bad = 0.0, 0
    for k, clip in enumerate(spec["clips"], 1):
        subs = [s for s in clip.get("subtitles", []) if s.get("style") != "place"]
        lines = [x for x in clip.get("audio", []) if "/lint/" in x["file"]]
        for s, ln in zip(subs, lines):
            expect = t0 + ln["start"]
            got, r = locate(mix, envelope(decode(ln["file"])), expect)
            off = got - expect
            ok = abs(off) <= a.tol
            bad += not ok
            print(f"  {clip['video']:<14} 字幕起点 {t0 + s['start']:6.2f}s  配音实际 {got:6.2f}s  "
                  f"偏差 {off:+.2f}s  相关 {r:.2f}  {'OK' if ok else '不同步'}  {s['text']}")
        t0 += len(decode(f"_post_tmp/c{k}.wav")) / SR
    print(f"\n各片段音轨累计 {t0:.2f}s；不同步 {bad} 句（容差 ±{a.tol}s）")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
