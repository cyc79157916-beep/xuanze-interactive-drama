#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一调色（逐帧，OpenCV + numpy）

目的：H3 每个镜头独立生成，色调、曝光会各不相同；这里分两步把它们拉到同一套“片子的色调”上：
  1. 按每个片段自己的抽样统计做自动校正：白平衡（部分灰世界）+ 曝光（伽马到目标亮度）
  2. 叠加一套全片统一的风格（对比度、饱和度、黑位抬升、暗角、胶片颗粒），
     再按场景微调色温：cool=会议室(冷)、neutral=办公室/街景、warm=家庭(暖)、night=夜晚

用法：Grader(sample_frames, look="cool")，之后对每一帧调用 grader(frame, 帧序号)。
"""

import cv2
import numpy as np

# 全片统一的基础参数
BASE = dict(target_luma=108, wb_strength=0.8, exposure_strength=0.9, vignette=0.16, grain=1.8,
            sat_strength=0.85)

# 各场景的微调（temp：正=偏暖，负=偏冷，单位约为百分比增益；target_sat：HSV 饱和度均值目标，0~255）
LOOKS = {
    "cool":    dict(temp=-6, target_sat=80, contrast=1.10, lift=5),
    "neutral": dict(temp=0,  target_sat=90, contrast=1.08, lift=4),
    "warm":    dict(temp=+7, target_sat=100, contrast=1.06, lift=4),
    "night":   dict(temp=-4, target_sat=70, contrast=1.12, lift=3, target_luma=88),
}


def stats(frames):
    """返回抽样帧的 (各通道均值 BGR, 平均亮度, 平均饱和度, 平均 B-R)，用于调试和对比"""
    arr = np.stack(frames).astype(np.float32)
    mean_bgr = arr.mean(axis=(0, 1, 2))
    luma = 0.114 * mean_bgr[0] + 0.587 * mean_bgr[1] + 0.299 * mean_bgr[2]
    sat = np.mean([cv2.cvtColor(f, cv2.COLOR_BGR2HSV)[..., 1].mean() for f in frames])
    return mean_bgr, float(luma), float(sat), float(mean_bgr[0] - mean_bgr[2])


class Grader:
    def __init__(self, sample_frames, look="neutral", **overrides):
        p = dict(BASE)
        p.update(LOOKS[look])
        p.update(overrides)
        self.p = p
        mean_bgr, _, _, _ = stats(sample_frames)

        # 1) 白平衡：各通道向灰色靠拢一部分
        gray = mean_bgr.mean()
        self.gain = np.clip((gray / np.maximum(mean_bgr, 1.0)) ** p["wb_strength"], 0.8, 1.25)

        # 2) 曝光：算出把平均亮度拉到目标值所需的伽马，只改正一部分，避免把夜景硬提亮
        balanced = mean_bgr * self.gain
        luma = 0.114 * balanced[0] + 0.587 * balanced[1] + 0.299 * balanced[2]
        luma = float(np.clip(luma, 8, 247))
        gamma = np.log(p["target_luma"] / 255.0) / np.log(luma / 255.0)
        self.gamma = float(np.clip(gamma ** p["exposure_strength"], 0.6, 1.5))

        self.lut = self._build_lut()
        self._vig = {}

        # 3) 饱和度：先看经过上面校正后的实际饱和度，再把它拉向该场景的目标值
        probe = [cv2.cvtColor(cv2.LUT(f, self.lut), cv2.COLOR_BGR2HSV)[..., 1].mean() for f in sample_frames]
        measured = max(float(np.mean(probe)), 1.0)
        self.sat = float(np.clip((p["target_sat"] / measured) ** p["sat_strength"], 0.5, 1.6))

    def _build_lut(self):
        p = self.p
        x = np.arange(256, dtype=np.float32) / 255.0
        temp = p["temp"] / 100.0
        temp_gain = np.array([1 - temp, 1.0, 1 + temp], dtype=np.float32)   # B,G,R
        luts = []
        for c in range(3):
            y = np.clip(x * self.gain[c] * temp_gain[c], 0, 1) ** self.gamma
            y = 0.5 + (y - 0.5) * p["contrast"]
            y = y * (1 - p["lift"] / 255.0) + p["lift"] / 255.0
            luts.append(np.clip(y * 255.0, 0, 255).astype(np.uint8))
        return np.stack(luts, axis=1).reshape(256, 1, 3)

    def _vignette(self, h, w):
        key = (h, w)
        if key not in self._vig:
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            r2 = ((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2
            self._vig[key] = (1.0 - self.p["vignette"] * np.clip(r2 / 2.0, 0, 1))[..., None]
        return self._vig[key]

    def __call__(self, frame, idx=0):
        out = cv2.LUT(frame, self.lut)
        hsv = cv2.cvtColor(out, cv2.COLOR_BGR2HSV).astype(np.float32)
        hsv[..., 1] = np.clip(hsv[..., 1] * self.sat, 0, 255)
        out = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32)
        out *= self._vignette(*out.shape[:2])
        if self.p["grain"] > 0:
            rng = np.random.default_rng(1000 + idx)
            out += rng.normal(0, self.p["grain"], out.shape[:2])[..., None]
        return np.clip(out, 0, 255).astype(np.uint8)
