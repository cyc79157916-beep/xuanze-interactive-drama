#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
占位音效 / 氛围配乐合成器（纯 numpy）。

MiniMax 音乐 API 对新用户关闭（2026-10-15 实测 HTTP 410 / status 2153 "no longer available to new users"），
且没有音效接口，所以这里用代码合成一批“能跑通流程”的占位素材：
  音效：鼠标点击、敲门、通用提示音、电梯叮、电话铃、心跳、关门砰、办公室底噪、脚步声、高跟鞋渐远、椅子挪动、
        街道/夜晚小区/楼道走廊/办公室环境声、键盘、开门、轻关门、消息叮（单声/三连）、车门、锁车、钥匙落瓷盘、
        床单摩擦、电动车驶过、鼓掌、叫好、说笑（原地/渐远）、酒杯放下、车窗摇下、车辆启动、检测仪报警长鸣、
        翻纸、门铃、手机落沙发闷响、鸟叫、风声、法槌、抽屉推上、锁舌咔嗒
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


# ------------------------------------------------------------------ 批次四新增：环境声
def street_ambient(sec=10):
    """街道：低频车流底噪 + 两辆车驶过（音调先升后降模拟多普勒）"""
    n = int(sec * SR)
    tt = np.arange(n) / SR
    x = rms_norm(fft_filter(pink(n), lo=60, hi=900), -30)
    x *= 0.85 + 0.15 * np.sin(2 * np.pi * 0.07 * tt)
    for at, dur in ((1.5, 2.2), (6.0, 2.8)):
        t2 = T(dur)
        env = np.sin(np.pi * t2 / dur) ** 2
        f = 350 + 250 * np.sin(np.pi * t2 / dur)
        car = np.sin(2 * np.pi * np.cumsum(f) / SR) * env * 0.25
        whoosh = fft_filter(rng.standard_normal(len(t2)), lo=500, hi=2500) * env * 0.5
        put(x, car + whoosh, at)
    return rms_norm(fade(x, 1.0, 1.0), -26)


def night_ambient(sec=10):
    """夜晚小区：很低的底噪 + 稀疏虫鸣"""
    n = int(sec * SR)
    x = rms_norm(fft_filter(pink(n), lo=80, hi=600), -38)
    at = 0.8
    while at < sec - 1:
        for k in range(3):                                   # 一簇三声虫鸣
            tt = T(0.06)
            put(x, np.sin(2 * np.pi * 4200 * tt) * np.sin(np.pi * tt / 0.06) ** 2 * 0.15, at + k * 0.09)
        at += float(rng.uniform(1.5, 3.0))
    return fade(x, 1.0, 1.0)


def corridor_ambient(sec=10):
    """楼道/走廊：room_tone 变体，底噪加一点空旷混响"""
    n = int(sec * SR)
    x = rms_norm(fft_filter(pink(n), lo=100, hi=1200), -34)
    ir = fft_filter(rng.standard_normal(int(0.4 * SR)), hi=2000) * np.exp(-T(0.4) / 0.1) * 0.15
    return fade(x + np.convolve(x, ir)[:n], 1.0, 1.0)


def _clack(vol=1.0):
    """一下键帽敲击"""
    tt = T(0.04)
    return (fft_filter(rng.standard_normal(len(tt)), lo=1800, hi=6000) * np.exp(-tt / 0.006)
            + np.sin(2 * np.pi * 2200 * tt) * np.exp(-tt / 0.004) * 0.3) * vol


def office_ambient(sec=10):
    """办公室：room_tone 变体，空调底噪 + 零星键盘声"""
    x = room_tone(sec)
    at = 1.2
    while at < sec - 1:
        for k in range(int(rng.integers(2, 6))):
            put(x, _clack(0.25), at + k * float(rng.uniform(0.09, 0.18)))
        at += float(rng.uniform(1.5, 3.0))
    return x


def keyboard(sec=3.0):
    """快速打字：密集的键帽敲击"""
    out = np.zeros(int(sec * SR))
    at = 0.1
    while at < sec - 0.1:
        put(out, _clack(float(rng.uniform(0.6, 1.0))), at)
        at += float(rng.uniform(0.08, 0.22))
    return peak_norm(out, 0.5)


def wind(sec=8):
    """风声：粉噪 + 缓慢的阵风起伏"""
    n = int(sec * SR)
    tt = np.arange(n) / SR
    x = fft_filter(pink(n), lo=100, hi=1200)
    gust = 0.4 + 0.6 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.13 * tt + 0.7)) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.043 * tt))
    return rms_norm(fade(x * gust, 1.0, 1.0), -26)


def birds(sec=6):
    """清晨鸟叫：几簇啁啾，音高快速抖动"""
    out = np.zeros(int(sec * SR))
    at = 0.3
    while at < sec - 0.5:
        f0 = float(rng.uniform(2500, 4500))
        for k in range(int(rng.integers(2, 5))):
            tt = T(0.12)
            f = f0 * (1 + 0.3 * np.sin(2 * np.pi * 25 * tt))
            put(out, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / 0.12) ** 2 * 0.5, at + k * 0.15)
        at += float(rng.uniform(0.8, 1.8))
    return peak_norm(out, 0.35)


# ------------------------------------------------------------------ 批次四新增：门 / 车 / 日常动作
def door_open():
    """开门：锁舌弹开 + 门轴轻响"""
    out = np.zeros(int(1.4 * SR))
    tt = T(0.05)
    put(out, np.sin(2 * np.pi * 2400 * tt) * np.exp(-tt / 0.004)
        + fft_filter(rng.standard_normal(len(tt)), lo=1500) * np.exp(-tt / 0.002) * 0.5, 0.05)
    tt = T(0.8)
    creak = np.sin(2 * np.pi * np.cumsum(220 + 160 * tt) / SR) * np.sin(np.pi * tt / 0.8) ** 2 * 0.25
    put(out, creak, 0.2)
    return peak_norm(out, 0.6)


def door_soft():
    """轻轻关门：柔和的低频碰响 + 锁舌入扣（区别于 door_slam 的砰）"""
    out = np.zeros(int(1.0 * SR))
    tt = T(0.4)
    put(out, np.sin(2 * np.pi * 75 * tt) * np.exp(-tt / 0.1)
        + fft_filter(rng.standard_normal(len(tt)), hi=350) * np.exp(-tt / 0.07) * 0.8, 0.1)
    tt = T(0.05)
    put(out, np.sin(2 * np.pi * 2000 * tt) * np.exp(-tt / 0.005) * 0.6, 0.3)
    return peak_norm(out, 0.6)


def car_door():
    """车门关上：金属闷响"""
    tt = T(0.6)
    thunk = np.sin(2 * np.pi * 90 * tt) * np.exp(-tt / 0.08)
    metal = fft_filter(rng.standard_normal(len(tt)), lo=200, hi=2500) * np.exp(-tt / 0.03) * 0.8
    return peak_norm(thunk + metal, 0.8)


def car_lock():
    """锁车提示音：两声短促的电子哔"""
    out = np.zeros(int(0.9 * SR))
    for at in (0.1, 0.35):
        tt = T(0.09)
        put(out, np.sin(2 * np.pi * 2500 * tt) * np.minimum(tt / 0.005, 1) * np.exp(-tt / 0.05) * 0.7, at)
    return peak_norm(out, 0.6)


def car_window(sec=1.8):
    """车窗摇下：电机嗡 + 齿轮声，到底一声闷响"""
    tt = T(sec)
    motor = np.sin(2 * np.pi * 170 * tt) * (0.6 + 0.4 * np.sin(2 * np.pi * 11 * tt))
    gear = fft_filter(rng.standard_normal(len(tt)), lo=250, hi=1400) * 0.5
    out = (motor + gear) * np.minimum(tt / 0.06, 1) * np.clip((sec - tt) / 0.1, 0, 1)
    tt2 = T(0.15)
    put(out, np.sin(2 * np.pi * 110 * tt2) * np.exp(-tt2 / 0.04), sec - 0.12)
    return peak_norm(out, 0.5)


def car_start(sec=3.2):
    """车辆启动：启动机突突 1 秒 + 怠速低频轰鸣"""
    tt = T(sec)
    n1 = int(1.0 * SR)
    gate = (np.sin(2 * np.pi * 7 * tt[:n1]) > 0) * 0.7 + 0.3
    out = np.concatenate([np.sin(2 * np.pi * 95 * tt[:n1]) * gate * np.minimum(tt[:n1] / 0.05, 1),
                          np.zeros(len(tt) - n1)])
    out += (np.sin(2 * np.pi * 58 * tt) + 0.4 * np.sin(2 * np.pi * 116 * tt)) * np.clip((tt - 1.0) / 0.5, 0, 1)
    out += fft_filter(rng.standard_normal(len(tt)), hi=250) * np.clip((tt - 1.2) / 0.5, 0, 1) * 0.7
    return peak_norm(fade(out, 0.02, 0.8), 0.55)


def scooter_pass(sec=3.5):
    """电动车驶过：电机啸叫由远及近再远去"""
    tt = T(sec)
    f = 500 + 300 * np.sin(np.pi * tt / sec)
    env = np.sin(np.pi * tt / sec) ** 1.5
    whine = (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * np.sin(2 * np.pi * np.cumsum(2 * f) / SR)) * env
    noise = fft_filter(rng.standard_normal(len(tt)), lo=400, hi=3000) * env * 0.5
    return peak_norm(whine * 0.5 + noise, 0.5)


def keys_dish():
    """钥匙放进瓷盘：钥匙串哗啦 + 碰上瓷器的清脆一声"""
    out = np.zeros(int(1.2 * SR))
    for at in (0.05, 0.11, 0.17, 0.24):
        tt = T(0.15)
        s = sum(np.sin(2 * np.pi * f * tt) for f in (3400, 4700, 5900)) * np.exp(-tt / 0.02)
        put(out, s * float(rng.uniform(0.4, 0.8)), at)
    tt = T(0.5)
    clink = (np.sin(2 * np.pi * 2600 * tt) + 0.6 * np.sin(2 * np.pi * 3900 * tt)) * np.exp(-tt / 0.12) * np.minimum(tt / 0.002, 1)
    put(out, clink, 0.3)
    return peak_norm(out, 0.55)


def bed_rustle(sec=2.5):
    """翻身时床单摩擦：宽频噪声随动作起伏两下"""
    n = int(sec * SR)
    tt = np.arange(n) / SR
    x = fft_filter(pink(n), lo=300, hi=3000)
    env = (0.3 + 0.7 * np.abs(np.sin(2 * np.pi * 0.9 * tt))) ** 2
    return peak_norm(x * env, 0.4)


def glass_down():
    """酒杯放下：玻璃碰桌面的清脆一声 + 低沉的桌面闷响"""
    out = np.zeros(int(0.9 * SR))
    tt = T(0.4)
    clink = (np.sin(2 * np.pi * 2100 * tt) + 0.7 * np.sin(2 * np.pi * 3150 * tt)
             + 0.4 * np.sin(2 * np.pi * 4700 * tt)) * np.exp(-tt / 0.09) * np.minimum(tt / 0.002, 1)
    put(out, clink, 0.08)
    tt2 = T(0.25)
    thud = np.sin(2 * np.pi * 130 * tt2) * np.exp(-tt2 / 0.05) * 0.6
    put(out, thud, 0.09)
    return peak_norm(out, 0.6)


def drawer_close():
    """抽屉推上：木质滑轨摩擦 + 到位的闷响"""
    out = np.zeros(int(1.2 * SR))
    tt = T(0.7)
    put(out, fft_filter(rng.standard_normal(len(tt)), lo=150, hi=800) * np.sin(np.pi * tt / 0.7) ** 2, 0.05)
    tt = T(0.2)
    put(out, np.sin(2 * np.pi * 95 * tt) * np.exp(-tt / 0.05), 0.75)
    return peak_norm(out, 0.7)


def latch_click():
    """锁舌咔嗒：咔 - 嗒 两声金属轻响"""
    out = np.zeros(int(0.5 * SR))
    for at, f in ((0.05, 2800), (0.13, 1800)):
        tt = T(0.05)
        put(out, np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.004)
            + fft_filter(rng.standard_normal(len(tt)), lo=1500) * np.exp(-tt / 0.002) * 0.5, at)
    return peak_norm(out, 0.6)


def phone_thud():
    """手机落在沙发上：高频被吸掉的闷响"""
    tt = T(0.5)
    thud = np.sin(2 * np.pi * 75 * tt) * np.exp(-tt / 0.07)
    soft = fft_filter(rng.standard_normal(len(tt)), hi=300) * np.exp(-tt / 0.06) * 0.8
    return peak_norm(thud + soft, 0.6)


def paper_flip(sec=1.6):
    """翻纸：两三下宽频的沙沙声"""
    out = np.zeros(int(sec * SR))
    for at, dur in ((0.1, 0.25), (0.6, 0.2), (1.1, 0.3)):
        tt = T(dur)
        put(out, fft_filter(rng.standard_normal(len(tt)), lo=800, hi=6000)
            * np.sin(np.pi * tt / dur) ** 1.5 * float(rng.uniform(0.7, 1.0)), at)
    return peak_norm(out, 0.5)


def gavel():
    """法槌：三记硬木敲击，比敲门更脆更沉"""
    out = np.zeros(int(2.0 * SR))
    for at in (0.05, 0.55, 1.05):
        tt = T(0.25)
        f = 180 + 120 * np.exp(-tt / 0.015)
        body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.04)
        crack = fft_filter(rng.standard_normal(len(tt)), lo=800, hi=4000) * np.exp(-tt / 0.006) * 0.9
        put(out, body + crack, at)
    return peak_norm(out, 0.8)


# ------------------------------------------------------------------ 批次四新增：提示音 / 人群
def _ding(f0=1568.0, dur=0.5):
    tt = T(dur)
    return (np.sin(2 * np.pi * f0 * tt) + 0.3 * np.sin(2 * np.pi * 2 * f0 * tt)) * np.exp(-tt / 0.15) * np.minimum(tt / 0.003, 1)


def msg_ding():
    """手机消息提示音：单声叮"""
    return peak_norm(_ding(1318.5, 0.8), 0.5)


def msg_ding3():
    """消息提示音连响三声"""
    out = np.zeros(int(1.6 * SR))
    for at in (0.0, 0.45, 0.9):
        put(out, _ding(1318.5, 0.6), at)
    return peak_norm(out, 0.5)


def doorbell():
    """门铃：叮 - 咚"""
    out = np.zeros(int(2.0 * SR))
    put(out, _ding(659.3, 0.9), 0.05)
    put(out, _ding(523.3, 1.2), 0.55)
    return peak_norm(out, 0.5)


def breathalyzer():
    """酒精检测仪报警：嘀、嘀、嘀——（长鸣）"""
    out = np.zeros(int(2.2 * SR))
    for at, d in ((0.05, 0.12), (0.25, 0.12), (0.5, 1.4)):
        tt = T(d)
        put(out, np.sin(2 * np.pi * 2800 * tt) * np.minimum(tt / 0.005, 1) * np.minimum((d - tt) / 0.05, 1) * 0.8, at)
    return peak_norm(out, 0.6)


def applause(sec=3.5):
    """鼓掌：大量随机掌声叠加"""
    out = np.zeros(int(sec * SR))
    for _ in range(int(sec * 28)):
        tt = T(0.03)
        clap = fft_filter(rng.standard_normal(len(tt)), lo=1000, hi=5000) * np.exp(-tt / 0.008)
        put(out, clap * float(rng.uniform(0.3, 1.0)), float(rng.uniform(0, sec - 0.05)))
    return peak_norm(fade(out, 0.05, 0.6), 0.55)


def _babble(sec, level):
    """人群喧哗底：粉噪 + 随机音节包络 + 音调抖动（说笑声的占位）"""
    n = int(sec * SR)
    tt = np.arange(n) / SR
    x = fft_filter(pink(n), lo=200, hi=2500)
    env = np.zeros(n)
    for _ in range(int(sec * 14)):
        c = int(rng.uniform(0, sec - 0.15) * SR)
        L = int(0.12 * SR)
        env[c:c + L] += np.sin(np.pi * np.arange(L) / L) ** 2 * float(rng.uniform(0.4, 1.0))
    env = np.minimum(env, 1.2)
    return rms_norm(x * env * (1 + 0.4 * np.sin(2 * np.pi * float(rng.uniform(3, 6)) * tt)), level)


def laughter(sec=4):
    """说笑声（占位：人群喧哗）"""
    return fade(_babble(sec, -24), 0.3, 0.8)


def cheering(sec=4):
    """叫好声：喧哗上加几声上扬的欢呼"""
    x = _babble(sec, -22)
    for at in (0.6, 1.8, 2.9):
        tt = T(0.6)
        put(x, np.sin(2 * np.pi * np.cumsum(300 + 250 * tt / 0.6) / SR) * np.sin(np.pi * tt / 0.6) ** 2 * 0.15, at)
    return fade(peak_norm(x, 0.5), 0.3, 0.8)


def laughter_away(sec=4):
    """走廊里远去的说笑声：喧哗渐弱"""
    x = _babble(sec, -26)
    x = x * np.linspace(1, 0.15, len(x)) ** 1.5
    return fade(x, 0.3, 0.5)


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
    # 批次四新增
    "street_ambient": street_ambient, "night_ambient": night_ambient,
    "corridor_ambient": corridor_ambient, "office_ambient": office_ambient,
    "keyboard": keyboard, "wind": wind, "birds": birds,
    "door_open": door_open, "door_soft": door_soft, "car_door": car_door, "car_lock": car_lock,
    "car_window": car_window, "car_start": car_start, "scooter_pass": scooter_pass,
    "keys_dish": keys_dish, "bed_rustle": bed_rustle, "drawer_close": drawer_close,
    "latch_click": latch_click, "phone_thud": phone_thud, "paper_flip": paper_flip, "gavel": gavel,
    "msg_ding": msg_ding, "msg_ding3": msg_ding3, "doorbell": doorbell, "breathalyzer": breathalyzer,
    "glass_down": glass_down,
    "applause": applause, "laughter": laughter, "cheering": cheering, "laughter_away": laughter_away,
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
