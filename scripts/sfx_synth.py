#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
占位音效 / 氛围配乐合成器（纯 numpy）。

MiniMax 音乐 API 对新用户关闭，且没有音效接口，所以这里用代码合成一批“能跑通流程”的占位素材：
  音效：鼠标点击、敲门、通用提示音、电梯叮、电话铃、心跳、关门砰、办公室底噪、脚步声、高跟鞋渐远、椅子挪动
  配乐：bgm_tense（压抑紧张）、bgm_sad（低沉伤感）
质量是“占位”级别，正式成片建议换成真实素材（放进 output/audio/sfx/ 同名覆盖即可，时间线 JSON 不用改）。

  python sfx_synth.py          生成全部（输出 output/audio/sfx/*.wav，已存在的不会覆盖）
  python sfx_synth.py --force  全部重新生成
"""

import sys
import wave
from pathlib import Path

import numpy as np

import h3_client as h3

sys.stdout.reconfigure(encoding="utf-8")

SR = 48000
OUT = h3.OUTPUT_DIR / "audio" / "sfx"
rng = np.random.default_rng(7)


def T(sec):
    return np.arange(int(sec * SR)) / SR


def fft_filter(x, lo=None, hi=None, order=2):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = np.ones_like(f)
    if hi:
        g *= 1 / np.sqrt(1 + (f / hi) ** (2 * order))
    if lo:
        g *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1e-9)) ** (2 * order))
    return np.fft.irfft(X * g, len(x))


def pink(n):
    X = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    X[1:] /= np.sqrt(f[1:])
    X[0] = 0
    x = np.fft.irfft(X, n)
    return x / np.max(np.abs(x))


def rms_db(x):
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)


def rms_norm(x, db):
    return x * 10 ** ((db - rms_db(x)) / 20)


def put(buf, sig, at):
    i = int(at * SR)
    j = min(len(buf), i + len(sig))
    if i < len(buf):
        buf[i:j] += sig[: j - i]


def peak_norm(x, peak=0.8):
    return x / (np.max(np.abs(x)) + 1e-9) * peak


def fade(x, fin=0.0, fout=0.0):
    x = x.copy()
    if fin:
        n = int(fin * SR)
        x[:n] *= np.linspace(0, 1, n)
    if fout:
        n = int(fout * SR)
        x[-n:] *= np.linspace(1, 0, n)
    return x


# ------------------------------------------------------------------ 音效
def click():
    out = np.zeros(int(0.3 * SR))
    for at in (0.02, 0.13):
        tt = T(0.03)
        burst = fft_filter(rng.standard_normal(len(tt)), lo=1500) * np.exp(-tt / 0.004)
        body = np.sin(2 * np.pi * 900 * tt) * np.exp(-tt / 0.003) * 0.4
        put(out, burst + body, at)
    return peak_norm(out, 0.6)


def knock():
    out = np.zeros(int(0.9 * SR))
    for at in (0.0, 0.2, 0.4):
        tt = T(0.3)
        f = 110 + 60 * np.exp(-tt / 0.03)
        body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.05)
        tap = fft_filter(rng.standard_normal(len(tt)), hi=900) * np.exp(-tt / 0.012) * 0.8
        put(out, body + tap, at)
    return peak_norm(out, 0.8)


def ping():
    out = np.zeros(int(1.2 * SR))
    for at, f0 in ((0.0, 1568.0), (0.14, 2093.0)):
        tt = T(0.9)
        s = (np.sin(2 * np.pi * f0 * tt) + 0.3 * np.sin(2 * np.pi * 2 * f0 * tt)) * np.exp(-tt / 0.22)
        put(out, s * np.minimum(tt / 0.003, 1), at)
    return peak_norm(out, 0.5)


def elevator_ding():
    tt = T(1.4)
    s = (np.sin(2 * np.pi * 988 * tt) + 0.25 * np.sin(2 * np.pi * 2964 * tt)) * np.exp(-tt / 0.4)
    return peak_norm(s * np.minimum(tt / 0.004, 1), 0.5)


def phone_ring():
    out = np.zeros(int(4.0 * SR))
    for at in (0.0, 2.0):
        tt = T(1.0)
        tone = np.sin(2 * np.pi * 440 * tt) + np.sin(2 * np.pi * 480 * tt)
        gate = (np.sin(2 * np.pi * 20 * tt) > 0).astype(float) * 0.6 + 0.4
        put(out, tone * gate * np.minimum(tt / 0.01, 1) * np.minimum((1.0 - tt) / 0.02, 1), at)
    return peak_norm(out, 0.5)


def heartbeat(bpm=66, beats=6):
    period = 60.0 / bpm
    out = np.zeros(int((beats * period + 0.8) * SR))
    for b in range(beats):
        for dt, amp in ((0.0, 1.0), (0.28, 0.7)):
            tt = T(0.35)
            f = 45 + 30 * np.exp(-tt / 0.03)
            s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.08) * np.minimum(tt / 0.006, 1)
            put(out, fft_filter(s, hi=180) * amp, b * period + dt)
    return peak_norm(out, 0.8)


def door_slam():
    tt = T(1.4)
    thud = np.sin(2 * np.pi * 55 * tt) * np.exp(-tt / 0.22)
    body = fft_filter(rng.standard_normal(len(tt)), hi=500) * np.exp(-tt / 0.12)
    crack = fft_filter(rng.standard_normal(len(tt)), lo=1200) * np.exp(-tt / 0.01) * 0.5
    return peak_norm(thud + 1.2 * body + crack, 0.85)


def room_tone(sec=20):
    n = int(sec * SR)
    tt = np.arange(n) / SR
    x = rms_norm(fft_filter(pink(n), lo=80, hi=1500), -34)
    x += rms_norm(np.sin(2 * np.pi * 50 * tt) + 0.5 * np.sin(2 * np.pi * 100 * tt), -48)
    x *= 0.9 + 0.1 * np.sin(2 * np.pi * 0.11 * tt)
    return fade(x, 1.0, 1.0)


def footsteps(sec=4.5, step=0.55):
    """平底鞋走在瓷砖地上：低沉的脚跟落地 + 轻微擦地声"""
    out = np.zeros(int(sec * SR))
    at = 0.1
    while at < sec - 0.3:
        tt = T(0.25)
        heel = fft_filter(rng.standard_normal(len(tt)), lo=150, hi=1800) * np.exp(-tt / 0.018)
        scuff = fft_filter(rng.standard_normal(len(tt)), lo=2000, hi=6000) * np.exp(-tt / 0.05) * 0.15
        put(out, (heel + scuff) * rng.uniform(0.8, 1.0), at)
        at += step * rng.uniform(0.95, 1.05)
    return peak_norm(out, 0.6)


def heels_away(sec=4.5, step=0.42):
    """高跟鞋在瓷砖走廊上渐远：清脆的鞋跟声，音量和高频随距离衰减，带一点走廊混响"""
    out = np.zeros(int(sec * SR))
    at = 0.1
    while at < sec - 0.3:
        dist = at / sec                      # 0 近 → 1 远
        tt = T(0.2)
        click_ = fft_filter(rng.standard_normal(len(tt)), lo=1200, hi=8000 - 5000 * dist) * np.exp(-tt / 0.008)
        tone = np.sin(2 * np.pi * 2400 * tt) * np.exp(-tt / 0.012) * 0.3
        put(out, (click_ + tone) * (1 - 0.8 * dist), at)
        at += step * rng.uniform(0.96, 1.04)
    ir = fft_filter(rng.standard_normal(int(0.5 * SR)), hi=4000) * np.exp(-T(0.5) / 0.12) * 0.08
    out = out + np.convolve(out, ir)[: len(out)]
    return peak_norm(fade(out, 0, 0.4), 0.6)


def _tick(strong=True):
    tt = T(0.05)
    f = 3200 if strong else 2600
    s = np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.004) + fft_filter(rng.standard_normal(len(tt)), lo=2000) * np.exp(-tt / 0.002) * 0.4
    return s


def clock_tick(sec=20):
    """墙上挂钟：每秒一下，"滴""答"交替"""
    out = np.zeros(int(sec * SR))
    for k in range(int(sec)):
        put(out, _tick(k % 2 == 0), 0.2 + k)
    return peak_norm(out, 0.5)


def clock_fast(sec=5.0):
    """闪回用：滴答声越来越快（间隔从 0.5 秒缩到 0.12 秒）"""
    out = np.zeros(int(sec * SR))
    at, gap, k = 0.05, 0.5, 0
    while at < sec - 0.05:
        put(out, _tick(k % 2 == 0) * (0.6 + 0.4 * at / sec), at)
        at += gap
        gap = max(gap * 0.88, 0.12)
        k += 1
    return peak_norm(out, 0.6)


def chair_scrape():
    """会议室里几把椅子先后挪动：低频摩擦 + 滑轮声"""
    out = np.zeros(int(3.0 * SR))
    for at, dur in ((0.1, 0.45), (0.7, 0.35), (1.3, 0.5), (2.0, 0.3)):
        tt = T(dur)
        env = np.sin(np.pi * tt / dur) ** 2
        rub = fft_filter(rng.standard_normal(len(tt)), lo=200, hi=1400) * env
        wobble = 1 + 0.5 * np.sin(2 * np.pi * rng.uniform(18, 30) * tt)
        put(out, rub * wobble * rng.uniform(0.6, 1.0), at)
    return peak_norm(out, 0.55)


# ------------------------------------------------------------------ 配乐
def bgm_tense(sec=60):
    n = int(sec * SR)
    tt = np.arange(n) / SR
    lfo = 0.5 + 0.5 * np.sin(2 * np.pi * 0.06 * tt + 1.0)
    drone = (np.sin(2 * np.pi * 55 * tt) + 0.6 * np.sin(2 * np.pi * 55.35 * tt)
             + 0.45 * np.sin(2 * np.pi * 82.41 * tt) + 0.25 * np.sin(2 * np.pi * 110 * tt + 0.5))
    drone = rms_norm(drone * (0.55 + 0.45 * lfo), -26)
    pad = rms_norm(fft_filter(pink(n), lo=60, hi=500) * (0.3 + 0.7 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.037 * tt))), -34)
    pulse = np.zeros(n)
    for k in range(int(sec // 2)):
        tp = T(0.5)
        put(pulse, np.sin(2 * np.pi * 44 * tp) * np.exp(-tp / 0.12) * np.minimum(tp / 0.01, 1) * 0.12, 1.0 + 2.0 * k)
    plucks = np.zeros(n)
    at = 3.0
    while at < sec - 6:
        f = float(rng.choice([98.0, 110.0, 130.81, 164.81]))
        tp = T(5.0)
        s = (np.sin(2 * np.pi * f * tp) + 0.35 * np.sin(2 * np.pi * 2 * f * tp)) * np.exp(-tp / 1.6) * np.minimum(tp / 0.005, 1) * 0.07
        for d, a in ((0.0, 1.0), (0.43, 0.45), (0.86, 0.2)):
            put(plucks, s * a, at + d)
        at += float(rng.uniform(4.0, 9.0))
    x = fade(drone + pad + pulse + plucks, 2.0, 3.0)
    return np.tanh(rms_norm(x, -22) * 1.2)


def bgm_sad(sec=64):
    n = int(sec * SR)
    chords = [(110.0, 130.81, 164.81, 220.0), (87.31, 110.0, 130.81, 174.61),
              (130.81, 164.81, 196.0, 261.63), (98.0, 123.47, 146.83, 196.0)] * 2
    x = np.zeros(n)
    seg = sec / len(chords)
    for i, ch in enumerate(chords):
        tt = T(seg + 3.0)
        env = np.sin(np.pi * np.clip(tt / (seg + 3.0), 0, 1)) ** 1.5
        for f in ch:
            put(x, (np.sin(2 * np.pi * f * tt) + 0.2 * np.sin(2 * np.pi * 2 * f * tt)) * env * 0.25, i * seg - 1.5 if i else 0)
    plucks = np.zeros(n)
    at = 5.0
    while at < sec - 6:
        f = float(rng.choice([440.0, 523.25, 659.25, 392.0]))
        tp = T(4.0)
        put(plucks, np.sin(2 * np.pi * f * tp) * np.exp(-tp / 1.2) * np.minimum(tp / 0.004, 1) * 0.05, at)
        at += float(rng.uniform(5.0, 10.0))
    x = fft_filter(x + plucks, hi=2500)
    return np.tanh(rms_norm(fade(x, 2.0, 3.0), -22) * 1.2)


ITEMS = {
    "click": click, "knock": knock, "ping": ping, "elevator_ding": elevator_ding, "phone_ring": phone_ring,
    "heartbeat": heartbeat, "door_slam": door_slam, "room_tone": room_tone,
    "footsteps": footsteps, "heels_away": heels_away, "chair_scrape": chair_scrape,
    "clock_tick": clock_tick, "clock_fast": clock_fast,
    "bgm_tense": bgm_tense, "bgm_sad": bgm_sad,
}


def save(name, x):
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(str(OUT / f"{name}.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    force = "--force" in sys.argv
    for name, fn in ITEMS.items():
        p = OUT / f"{name}.wav"
        if p.exists() and not force:
            print(f"  {name:<14} 已存在，跳过")
            continue
        x = fn()
        save(name, x)
        print(f"  {name:<14} {len(x) / SR:5.1f}s  峰值 {20 * np.log10(np.max(np.abs(x)) + 1e-9):6.1f} dB  RMS {rms_db(x):6.1f} dB")


if __name__ == "__main__":
    main()
