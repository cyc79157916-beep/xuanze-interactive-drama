#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
后期流水线：屏幕文字叠加 + 字幕 → 配音混音 → 拼接 → 响度归一 → 导出；出片后用 check_sync.py 核对音画同步

  python post.py shots/post_demo.json

时间线 JSON 里的素材路径均相对 output/ 目录。
画面处理用 OpenCV + PIL（不依赖 ffmpeg 的 libass / 字体路径），ffmpeg 只负责编码、混音、拼接。
OpenCV 在 Windows 打不开中文路径，所以整个流程 chdir 到 output/，只用 ASCII 相对路径。
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import grade

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
FONT = "C:/Windows/Fonts/msyh.ttc"
FONT_B = "C:/Windows/Fonts/msyhbd.ttc"

# 字幕样式：对白 / 内心独白 / 旁白 / 场景说明 / 大标题
STYLES = {
    "dialogue": dict(size=40, color=(255, 255, 255), stroke=3, pos="bottom"),
    "inner": dict(size=38, color=(255, 236, 170), stroke=3, pos="bottom", prefix="（", suffix="）"),
    "narration": dict(size=40, color=(200, 225, 255), stroke=3, pos="bottom", bold=True),
    "place": dict(size=30, color=(255, 255, 255), stroke=0, pos="topleft", box=(0, 0, 0, 150)),
    "title": dict(size=64, color=(255, 255, 255), stroke=4, pos="center", bold=True),
    "card": dict(size=34, color=(215, 215, 215), stroke=0, pos="lower"),      # 片尾卡大标题下面的一行小字
    "list": dict(size=46, color=(255, 255, 255), stroke=0, pos="center", bold=True),   # 处分／判决清单，逐行叠加
    "law": dict(size=40, color=(225, 225, 225), stroke=3, pos="center"),               # 法条卡与对白同字号、同描边
    "caption": dict(size=28, color=(225, 225, 225), stroke=1, pos="topleft", box=(0, 0, 0, 130)),
}


def _font(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size)


# ------------------------------------------------------------------ 文字渲染
def render_text(text, style, frame_w):
    """把一条字幕渲染成带透明度的 RGBA 小图（自动按像素宽度换行）"""
    st = STYLES[style]
    font = _font(st["size"], st.get("bold", False))
    text = st.get("prefix", "") + text + st.get("suffix", "")
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    maxw = int(frame_w * 0.82)
    lines = []
    for seg in text.split(chr(10)):                   # 文字里的换行是硬换行，每一段再按宽度自动折行
        cur = ""
        for ch in seg:
            if cur and probe.textlength(cur + ch, font=font) > maxw:
                lines.append(cur)
                cur = ch
            else:
                cur += ch
        lines.append(cur)
    lh = int(st["size"] * 1.35)
    pad = 14 if st.get("box") else st.get("stroke", 0) + 2
    w = max(int(probe.textlength(l, font=font)) for l in lines) + pad * 2
    h = lh * len(lines) + pad * 2
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if st.get("box"):
        d.rounded_rectangle((0, 0, w - 1, h - 1), radius=8, fill=st["box"])
    for i, l in enumerate(lines):
        x = (w - int(probe.textlength(l, font=font))) // 2
        d.text((x, pad + i * lh), l, font=font, fill=st["color"] + (255,),
               stroke_width=st.get("stroke", 0), stroke_fill=(0, 0, 0, 255))
    return np.array(img)


def blit_rgba(frame, rgba, x, y):
    h, w = rgba.shape[:2]
    H, W = frame.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x0 >= x1 or y0 >= y1:
        return
    sub = rgba[y0 - y:y1 - y, x0 - x:x1 - x]
    a = sub[..., 3:4].astype(np.float32) / 255.0
    bgr = sub[..., 2::-1].astype(np.float32)          # RGBA -> BGR
    roi = frame[y0:y1, x0:x1].astype(np.float32)
    frame[y0:y1, x0:x1] = (roi * (1 - a) + bgr * a).astype(np.uint8)


def place_subtitle(frame, rgba, style, dy=0):
    H, W = frame.shape[:2]
    h, w = rgba.shape[:2]
    pos = STYLES[style]["pos"]
    if pos == "bottom":
        x, y = (W - w) // 2, H - int(H * 0.07) - h
    elif pos == "topleft":
        x, y = int(W * 0.03), int(H * 0.05)
    elif pos == "top":
        x, y = (W - w) // 2, int(H * 0.11)
    elif pos == "lower":
        x, y = (W - w) // 2, int(H * 0.60)
    else:
        x, y = (W - w) // 2, (H - h) // 2
    blit_rgba(frame, rgba, x, y + dy)      # dy：清单卡逐行叠加时的行偏移（像素，下正）


# ------------------------------------------------------------------ 屏幕表格 + 透视贴图
def render_table(spec, size=(960, 540)):
    W, H = size
    img = Image.new("RGB", (W, H), (245, 247, 250))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 76), fill=(30, 60, 110))
    d.text((28, 14), spec.get("title", ""), font=_font(42, True), fill=(255, 255, 255))
    header, rows = spec["header"], spec["rows"]
    top = 96
    rh = (H - top - 20) // (len(rows) + 1)
    cw = spec.get("col_widths") or [1] * len(header)
    xs = [24]
    for c in cw:
        xs.append(xs[-1] + int((W - 48) * c / sum(cw)))
    d.rectangle((24, top, W - 24, top + rh), fill=(220, 226, 236))
    for j, c in enumerate(header):
        d.text((xs[j] + 12, top + rh // 2 - 20), str(c), font=_font(34, True), fill=(40, 40, 40))
    for i, row in enumerate(rows):
        y = top + rh * (i + 1)
        hl = i in spec.get("highlight_rows", [])
        d.rectangle((24, y, W - 24, y + rh), fill=(255, 205, 205) if hl else (255, 255, 255), outline=(210, 210, 210))
        for j, c in enumerate(row):
            d.text((xs[j] + 12, y + rh // 2 - 20), str(c), font=_font(34, hl),
                   fill=(200, 0, 0) if hl else (40, 40, 40))
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)


def render_notice(spec, size=(540, 935)):           # 宽高比按 4-08 实拍的手机屏幕（约 1:1.73）
    """手机锁屏 + 一条消息通知（4-08 小王发来微信）。图标是通用的绿色圆角方块加对话气泡，不画真实 App 的标志。
    spec: {"app": "微信", "sender": "小王", "text": "…", "clock": "14:32", "date": "10月14日 星期二"}"""
    W, H = size
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):                                  # 深蓝到深紫的锁屏渐变
        u = y / H
        d.line([(0, y), (W, y)], fill=(int(18 + 20 * u), int(28 + 8 * u), int(58 + 30 * u)))
    clock = spec.get("clock", "14:32")
    f = _font(150)
    d.text(((W - d.textlength(clock, font=f)) / 2, 130), clock, font=f, fill=(255, 255, 255))
    f = _font(32)
    date = spec.get("date", "")
    d.text(((W - d.textlength(date, font=f)) / 2, 320), date, font=f, fill=(225, 230, 240))
    x0, y0, x1, y1 = 28, 430, W - 28, 430 + 215         # 通知卡片
    d.rounded_rectangle((x0, y0, x1, y1), radius=34, fill=(242, 242, 245))
    d.rounded_rectangle((x0 + 24, y0 + 24, x0 + 84, y0 + 84), radius=14, fill=(46, 182, 84))
    d.ellipse((x0 + 36, y0 + 38, x0 + 72, y0 + 66), fill=(255, 255, 255))
    d.polygon([(x0 + 44, y0 + 62), (x0 + 40, y0 + 74), (x0 + 54, y0 + 64)], fill=(255, 255, 255))
    d.text((x0 + 100, y0 + 34), spec.get("app", "消息"), font=_font(28), fill=(90, 90, 96))
    d.text((x1 - 110, y0 + 34), "现在", font=_font(26), fill=(120, 120, 126))
    d.text((x0 + 24, y0 + 100), spec.get("sender", ""), font=_font(34, True), fill=(20, 20, 24))
    body, f = spec.get("text", ""), _font(32)
    while d.textlength(body, font=f) > x1 - x0 - 48 and len(body) > 1:
        body = body[:-2] + "…"
    d.text((x0 + 24, y0 + 144), body, font=f, fill=(40, 40, 46))
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)


def render_chat(spec, size=(540, 935)):
    W, H = size
    img = Image.new("RGB", (W, H), (237, 240, 244))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 100), fill=(31, 42, 56))
    title = spec.get("sender", "消息")
    f = _font(34, True)
    d.text(((W - d.textlength(title, font=f)) / 2, 30), title, font=f, fill=(255, 255, 255))
    y = 140
    for message in spec.get("messages", []):
        own = message.get("from") == "me"
        text = message["text"]
        f = _font(29)
        maxw = 390
        lines, cur = [], ""
        for ch in text:
            if cur and d.textlength(cur + ch, font=f) > maxw:
                lines.append(cur)
                cur = ch
            else:
                cur += ch
        lines.append(cur)
        w = max(int(d.textlength(line, font=f)) for line in lines) + 36
        h = len(lines) * 44 + 30
        x = W - w - 24 if own else 24
        d.rounded_rectangle((x, y, x + w, y + h), radius=18, fill=(149, 226, 117) if own else (255, 255, 255))
        for i, line in enumerate(lines):
            d.text((x + 18, y + 15 + i * 44), line, font=f, fill=(25, 30, 35))
        y += h + 28
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)


def screen_texture(s, tables):
    """screens 支持表格、手机锁屏通知、微信聊天页和纯色遮挡。"""
    if "notice" in s:
        return render_notice(s["notice"])
    if "chat" in s:
        return render_chat(s["chat"])
    if "solid" in s:
        return np.full((64, 64, 3), s["solid"], dtype=np.uint8)
    return render_table(tables[s["table"]])


def quad_at(keyframes, t):
    """四角点关键帧线性插值（corner pin），keyframes: [{t, quad:[[x,y]*4]}]，顺序 左上/右上/右下/左下"""
    ks = sorted(keyframes, key=lambda k: k["t"])
    if t <= ks[0]["t"]:
        return np.float32(ks[0]["quad"])
    if t >= ks[-1]["t"]:
        return np.float32(ks[-1]["quad"])
    for a, b in zip(ks, ks[1:]):
        if a["t"] <= t <= b["t"]:
            u = (t - a["t"]) / (b["t"] - a["t"])
            return np.float32(a["quad"]) * (1 - u) + np.float32(b["quad"]) * u


def paste_screen(frame, tex, quad, alpha=1.0, key=None):
    """把表格贴到屏幕四边形里。key：屏幕前有人物遮挡时，按原画面像素判断前景（不覆盖）：
    luma=灰度低于该值视为前景（头发、西装）；warm=(B-R)低于该值视为前景（肤色偏暖，屏幕偏冷）"""
    h, w = tex.shape[:2]
    qw = max(int(np.linalg.norm(quad[1] - quad[0])), 1)
    if qw * 2 < w:                       # 表格比屏幕大很多时先按面积平均缩小，避免小字走样
        s = qw * 2 / w
        tex = cv2.resize(tex, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
        h, w = tex.shape[:2]
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), quad)
    H, W = frame.shape[:2]
    warped = cv2.warpPerspective(tex, M, (W, H), flags=cv2.INTER_LINEAR)
    mask = np.zeros((H, W), np.uint8)
    cv2.fillConvexPoly(mask, quad.astype(np.int32), 255)
    m = mask.astype(np.float32) / 255.0 * alpha
    if key:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        is_fg = gray < key.get("luma", 0)
        if "bright" in key:                  # 屏幕是暗的（如熄屏手机），比它亮的像素（手）当前景
            is_fg |= gray > key["bright"]
        if "warm" in key:
            is_fg |= (frame[..., 0].astype(np.int16) - frame[..., 2].astype(np.int16)) < key["warm"]
        fg = is_fg.astype(np.uint8) * 255
        fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))   # 去掉屏幕内的孤立暗点
        fg = cv2.GaussianBlur(fg, (5, 5), 0)                                   # 边缘柔化
        m = m * (1 - fg.astype(np.float32) / 255.0)
    m = m[..., None]
    frame[:] = (frame.astype(np.float32) * (1 - m) + warped.astype(np.float32) * m).astype(np.uint8)


# ------------------------------------------------------------------ 单个片段
def sample_frames(video, n=6, skip=0):
    """均匀抽样几帧，给调色做统计（同一个片段用同一套参数，避免帧间闪烁）；skip 为剪掉的开头帧数"""
    cap = cv2.VideoCapture(video)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    frames = []
    for i in np.linspace(skip, total - 1, n).astype(int):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
        ok, f = cap.read()
        if ok:
            frames.append(f)
    cap.release()
    return frames


def process_clip(clip, tables, silent_path, default_look="neutral"):
    """逐帧：屏幕表格 → 统一调色 → 字幕，写出无声 mp4。返回 (fps, 实际时长秒)。
    片段里写 "grade": false 可关闭调色，"look": "cool|neutral|warm|night" 选场景色调；
    "trim": 秒 剪掉素材开头（例如 H3 坏帧），"flip": true 水平翻转（修跳边）。字幕、屏幕贴图的时间都按剪完后的片段计"""
    cap = cv2.VideoCapture(clip["video"])
    if not cap.isOpened():
        raise SystemExit(f"打不开视频 output/{clip['video']}")
    fps = cap.get(cv2.CAP_PROP_FPS)
    skip = int(round(clip.get("trim", 0) * fps))
    grader = None
    if clip.get("grade", True):
        grader = grade.Grader(sample_frames(clip["video"], skip=skip), look=clip.get("look", default_look))
    for _ in range(skip):                      # 逐帧读掉，比按帧号跳转更准
        cap.read()
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    vw = cv2.VideoWriter(silent_path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (W, H))
    subs = [(s["start"], s["end"], render_text(s["text"], s.get("style", "dialogue"), W), s.get("style", "dialogue"),
             s.get("dy", 0)) for s in clip.get("subtitles", [])]
    screens = [(s, screen_texture(s, tables)) for s in clip.get("screens", [])]
    n = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if clip.get("flip"):                   # 水平翻转：修轴线跳边（如 4-06 小王站到了画面左边）
            frame = cv2.flip(frame, 1)
        t = n / fps
        if clip.get("cut") and t >= clip["cut"]:
            break
        for s, tex in screens:
            if s.get("start", 0) <= t <= s.get("end", 1e9):
                fade = s.get("fade_in", 0)       # 屏幕亮起：在 fade_in 秒内从 0 渐变到全亮
                alpha = min((t - s.get("start", 0)) / fade, 1.0) if fade else 1.0
                paste_screen(frame, tex, quad_at(s["keyframes"], t), alpha=alpha, key=s.get("key"))
        if grader:
            frame = grader(frame, n)
        base = frame.copy()
        for a, b, rgba, style, dy in subs:
            if a <= t < b:
                place_subtitle(frame, rgba, style, dy)
        vw.write(frame)
        n += 1
    cap.release()
    # "hold": 秒 —— 最后一帧定格（5-04 推近眼睛后停住），字幕照常按时间显示
    for _ in range(int(round(clip.get("hold", 0) * fps)) if n else 0):
        t, frame = n / fps, base.copy()
        for a, b, rgba, style, dy in subs:
            if a <= t < b:
                place_subtitle(frame, rgba, style, dy)
        vw.write(frame)
        n += 1
    vw.release()
    return fps, n / fps


# ------------------------------------------------------------------ ffmpeg 步骤
def run_ffmpeg(args):
    r = subprocess.run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error"] + args, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg 失败:\n" + r.stderr.decode("utf-8", "replace")[-1500:])


def mux(silent, audio_events, dur, dst):
    """无声视频 + 若干配音（按起点延时、可调音量）→ H.264 + AAC 的 dst（单镜预览用），同时导出同名 .wav。
    拼接用 .wav：PCM 按采样点精确拼接；如果直接拼 AAC，每段开头约 21ms 的编码器预滚会逐段累积，后面的镜头声音越来越晚。
    没有配音时也生成等长静音，保证每段音轨和画面一样长。返回 wav 路径"""
    wav = dst[:-4] + ".wav"
    args = []
    for ev in audio_events:
        # seek：从素材的第几秒开始取声音（剪过开头的音画同出镜头，自带音轨要跟着画面一起剪）
        args += (["-ss", f"{ev['seek']:.3f}"] if ev.get("seek") else []) + ["-i", ev["file"]]
    if audio_events:
        parts, labels = [], []
        for k, ev in enumerate(audio_events):
            ms = int(ev.get("start", 0) * 1000)
            echo = ",aecho=0.8:0.6:110|230:0.45|0.25" if ev.get("echo") else ""     # 闪回里的台词碎片：回声
            parts.append(f"[{k}:a]adelay={ms}:all=1,volume={ev.get('gain_db', 0)}dB{echo},"
                         f"aresample=48000,aformat=channel_layouts=stereo[a{k}]")
            labels.append(f"[a{k}]")
        # 音轨必须用静音补满到画面长度：否则拼接后按顺序播放时，后面镜头的声音会整体提前（音画不同步）
        parts.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=longest,"
                                       f"apad=pad_dur={dur:.3f},atrim=0:{dur:.3f}[aout]")
        args += ["-filter_complex", ";".join(parts), "-map", "[aout]"]
    else:
        args += ["-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
    run_ffmpeg(args + ["-t", f"{dur:.3f}", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", wav])
    run_ffmpeg(["-i", silent, "-i", wav, "-map", "0:v", "-map", "1:a", "-t", f"{dur:.3f}",
                "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "24",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", dst])
    return wav


def concat(parts, wavs, dst):
    """画面：各段 mp4 无损拼接；声音：各段 wav 精确拼接后只编码一次 AAC"""
    Path("_concat_v.txt").write_text("".join(f"file '{p}'\n" for p in parts), encoding="utf-8")
    Path("_concat_a.txt").write_text("".join(f"file '{w}'\n" for w in wavs), encoding="utf-8")
    run_ffmpeg(["-f", "concat", "-safe", "0", "-i", "_concat_v.txt", "-f", "concat", "-safe", "0", "-i", "_concat_a.txt",
                "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", dst])


def finalize(src, dst, bgm=None, dur=None):
    """整片响度归一到 -16 LUFS，画面不重编码。
    有背景乐时：先用人声/音效总线做侧链，在有人说话时自动压低背景乐，再混合、整体归一。
    被压低后的背景乐单独导出到 _post_tmp/bgm_ducked.wav，便于核对压低是否生效。"""
    if not bgm:
        run_ffmpeg(["-i", src, "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", dst])
        return
    args, parts, labels = ["-i", src], [], []
    for k, b in enumerate(bgm, start=1):
        args += ["-stream_loop", "-1", "-i", b["file"]]
        fi, fo = b.get("fade_in", 1.5), b.get("fade_out", 2.5)
        end = b.get("end", dur)
        length = end - b.get("start", 0)
        parts.append(f"[{k}:a]atrim=0:{length:.3f},asetpts=PTS-STARTPTS,"
                     f"afade=t=in:st=0:d={fi},afade=t=out:st={max(length - fo, 0):.3f}:d={fo},"
                     f"volume={b.get('gain_db', -4)}dB,adelay={int(b.get('start', 0) * 1000)}:all=1,"
                     f"aresample=48000,aformat=channel_layouts=stereo[b{k}]")
        labels.append(f"[b{k}]")
    if len(labels) == 1:
        parts.append(f"{labels[0]}anull[bgm]")
    else:
        parts.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0[bgm]")
    parts.append("[0:a]asplit=2[vo][sc]")
    duck = bgm[0].get("duck", {})
    parts.append(f"[bgm][sc]sidechaincompress=threshold={duck.get('threshold', 0.02)}:ratio={duck.get('ratio', 8)}:"
                 f"attack={duck.get('attack', 25)}:release={duck.get('release', 600)}:makeup=1[bgd]")
    parts.append("[bgd]asplit=2[bgd1][bgd2]")
    parts.append("[vo][bgd1]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-16:TP=-1.5:LRA=11[aout]")
    args += ["-filter_complex", ";".join(parts),
             "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", dst,
             "-map", "[bgd2]", "-c:a", "pcm_s16le", "_post_tmp/bgm_ducked.wav"]
    run_ffmpeg(args)


def probe(path):
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", path], capture_output=True)
    return [l.strip() for l in r.stderr.decode("utf-8", "replace").splitlines() if "Duration" in l or "Stream" in l]


def loudness(path):
    """音频体检：平均/峰值音量（dB）。峰值低于 -50 dB 基本等于静音"""
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", path, "-af", "volumedetect", "-vn", "-f", "null", "-"],
                       capture_output=True)
    return [l.split("]")[-1].strip() for l in r.stderr.decode("utf-8", "replace").splitlines()
            if "mean_volume" in l or "max_volume" in l]


def main():
    spec_path = Path(sys.argv[1]).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    OUT.mkdir(exist_ok=True)
    os.chdir(OUT)
    tmp = Path("_post_tmp")
    tmp.mkdir(exist_ok=True)

    parts, wavs = [], []
    total = 0.0
    for k, clip in enumerate(spec["clips"], 1):
        silent, part = f"_post_tmp/c{k}_silent.mp4", f"_post_tmp/c{k}.mp4"
        print(f"[片段{k}] {clip['video']}：叠加屏幕文字 + 字幕 ...", flush=True)
        fps, dur = process_clip(clip, spec.get("tables", {}), silent, spec.get("default_look", "neutral"))
        total += dur
        print(f"[片段{k}] 混入 {len(clip.get('audio', []))} 条配音/音效并编码（{dur:.2f}s）...", flush=True)
        wavs.append(mux(silent, clip.get("audio", []), dur, part))
        parts.append(part)

    dst = spec["out"]
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    print(f"拼接 {len(parts)} 个片段 ...", flush=True)
    concat(parts, wavs, "_post_tmp/joined.mp4")
    print("整片混入背景乐（人声处自动压低）、响度归一并导出 ..." if spec.get("bgm") else "整片响度归一并导出 ...", flush=True)
    finalize("_post_tmp/joined.mp4", dst, spec.get("bgm"), total)
    print(f"完成 -> output/{dst}")
    for line in probe(dst):
        print("  ", line)
    for line in loudness(dst):
        print("   音频体检:", line)


if __name__ == "__main__":
    main()
