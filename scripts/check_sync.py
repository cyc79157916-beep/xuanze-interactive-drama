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

import cv2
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


def video_seconds(clip):
    cap = cv2.VideoCapture(clip["video"])
    fps = cap.get(cv2.CAP_PROP_FPS)
    seconds = cap.get(cv2.CAP_PROP_FRAME_COUNT) / fps
    cap.release()
    seconds = seconds - clip.get("trim", 0) + clip.get("hold", 0)
    if clip.get("cut"):
        seconds = min(seconds, clip["cut"]) + clip.get("hold", 0)
    return seconds


def locate(mix_env, line_env, expect, search):
    """在 expect 前后 search 秒内找最像的位置，返回 (实际起点秒, 相关系数)。
    search 不能超过相邻台词间距的一半，否则会匹配到隔壁那句（闪回蒙太奇里每句只隔 1 秒）"""
    lo = max(int((expect - search) / HOP), 0)
    hi = min(int((expect + search) / HOP), len(mix_env) - len(line_env))
    best, best_lag = -1.0, lo
    b = line_env - line_env.mean()
    for lag in range(lo, hi + 1):
        a = mix_env[lag:lag + len(line_env)]
        a = a - a.mean()
        r = float((a * b).sum() / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))
        if r > best:
            best, best_lag = r, lag
    return best_lag * HOP, best


NARROW = 0.25       # 先在预期位置附近窄搜；相关度够高就说明这句在正确的位置上
WIDE = 1.5          # 窄搜对不上时再宽搜，用来抓真正的整体错位
MIN_R = 0.5         # 相关度低于这个值就认为定位不可靠


def judge(mix_env, line_env, expect, tol):
    """返回 (判定, 实际秒, 相关系数)。判定：OK / 不同步 / 判定不了"""
    got, r = locate(mix_env, line_env, expect, NARROW)
    if r >= MIN_R:
        return ("OK" if abs(got - expect) <= tol else "不同步"), got, r
    got, r = locate(mix_env, line_env, expect, WIDE)
    if r >= MIN_R and abs(got - expect) > tol:
        return "不同步", got, r
    return "判定不了", got, r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("timeline")
    ap.add_argument("--tol", type=float, default=0.1)
    a = ap.parse_args()
    spec = json.loads(Path(a.timeline).resolve().read_text(encoding="utf-8"))
    os.chdir(ROOT / "output")

    mix = envelope(decode(spec["out"]))
    print(f"成片音频顺序解码长度 {len(mix) * HOP:.2f}s")

    t0, bad, unsure = 0.0, 0, 0
    for k, clip in enumerate(spec["clips"], 1):
        subs = [s for s in clip.get("subtitles", []) if s.get("style") != "place"]
        lines = [x for x in clip.get("audio", []) if "/lint/" in x["file"]]
        for s, ln in zip(subs, lines):
            expect = t0 + ln["start"]
            verdict, got, r = judge(mix, envelope(decode(ln["file"])), expect, a.tol)
            bad += verdict == "不同步"
            unsure += verdict == "判定不了"
            print(f"  {clip['video']:<14} 字幕起点 {t0 + s['start']:6.2f}s  配音实际 {got:6.2f}s  "
                  f"偏差 {got - expect:+.2f}s  相关 {r:.2f}  {verdict}  {s['text']}")
        t0 += video_seconds(clip)
    note = f"；无法判定 {unsure} 句（相关性太低，多半是背景声太重）" if unsure else ""
    print(f"\n各片段音轨累计 {t0:.2f}s；不同步 {bad} 句（容差 ±{a.tol}s）{note}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
