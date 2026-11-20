#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
分镜 → 后期时间线：把 shots/episode{N}.json 的一段镜头转成 post.py 能读的时间线 JSON

  python build_timeline.py --shots 1-01:1-05 --out final/ep1_pilot.mp4 --name pilot
      → shots/post_ep1_pilot.json，然后 python post.py shots/post_ep1_pilot.json

- 视频：output/<镜头id>.mp4（没下载的镜头跳过并提示；--placeholder 时用 output/_placeholder/ 占位画面补齐）；色调取镜头的 look
- 卡片镜头：card_lines 黑屏清单卡逐行叠加（每行一声鼓点，占位用提示音）；by_ending 法条卡由 build_nodes.py 按结局展开
- 台词：逐句配音走 tts_client.speak_cached（和 lint_lines.py 共用缓存，预检过的台词不再计费），
  第一句从 LEAD_IN 开口、换人停 GAP；内心独白用 inner 样式，旁白用 narration，其余用 dialogue
- 音画同出镜头（native_audio）：普通对白不叠配音，直接用 H3 自带音轨；字幕按音轨里检测到的说话区间对齐；dub=post 的对白使用 TTS，原生音轨默认保留环境声，单镜可用 mute_native_audio=true 屏蔽意外人声
- 场景字幕：镜头的 subtitle → place 样式，显示 0–3 秒；caption → 顶部剧情信息卡，build_nodes 已按路径过滤条件
- 音效：按 audio 字段里的关键词对应 output/audio/sfx/*.wav；背景乐统一在整段铺 bgm
- 手工补充（排名表、屏幕四角坐标、音量微调）写在 shots/post_overrides_ep{N}.json：
  顶层 tables / bgm 直接采用；shots.<镜头id> 里 subtitles、audio 追加，其余键覆盖
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np

import h3_client as h3
import tts_client
from lint_lines import GAP, LEAD_IN

sys.stdout.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
HOLD = 0.3          # 字幕在配音结束后多停留一会儿
PLACE_SEC = 3.0
DIALOGUE_DB = -20.0 # 音画同出镜头里画面内台词的目标响度（10ms 包络、说话部分的平均 dB）

# 关键词 → (音效文件, 起点秒, 音量 dB)；"背景乐" 由整段 bgm 负责。先命中先生效，排错顺序会被通用词抢走：
# "锁车/连响三声/消息提示音"要在"叮/提示音"前，"门铃"在"铃"前，"键盘/法槌/隔板"在"敲"前，
# "车门/轻轻"在"关门"前，"远去的说笑"在"说笑"和环境声前
SFX = [
    (("鼠标", "点击"), "click", 0.15, -8),
    (("连响三声",), "msg_ding3", 0.1, -10),         # 消息提示音连响三声，排在通用"提示音"前
    (("锁车",), "car_lock", 0.3, -12),              # "锁车的提示音"含"提示音"，排前
    (("消息提示音",), "msg_ding", 0.2, -10),        # "手机消息提示音'叮'"含"叮"，排前
    (("门铃",), "doorbell", 0.2, -10),              # 含"铃"，排在电话铃前
    (("心跳",), "heartbeat", 0.0, -14),
    (("键盘",), "keyboard", 0.1, -14),              # "键盘敲击声"含"敲"，排前
    (("法槌",), "gavel", 0.0, -8),                  # "法槌敲击声"含"敲"，排前
    (("隔板",), "knock", 0.1, -12),                 # 敲隔板：占位先共用敲门声，排前显式声明
    (("敲",), "knock", 0.2, -8),
    (("叮", "提示音"), "ping", 0.2, -10),
    (("铃",), "phone_ring", 0.2, -10),
    (("车门",), "car_door", 0.2, -12),              # "车门关上"含"关门"，排前
    (("轻轻",), "door_soft", 0.2, -14),             # "轻轻的关门声"含"关门"，排前
    (("关门", "摔门"), "door_slam", 0.2, -12),
    (("开门",), "door_open", 0.2, -12),
    (("钥匙",), "keys_dish", 0.3, -14),
    (("酒杯",), "glass_down", 0.2, -14),
    (("车窗",), "car_window", 0.1, -14),
    (("启动",), "car_start", 0.3, -14),             # 车辆启动的声音
    (("检测仪", "报警"), "breathalyzer", 0.1, -10),
    (("翻纸",), "paper_flip", 0.1, -14),
    (("闷响",), "phone_thud", 0.2, -12),            # 手机落在沙发上的闷响
    (("床单",), "bed_rustle", 0.2, -16),            # 翻身时床单的摩擦声
    (("抽屉",), "drawer_close", 0.1, -14),
    (("锁舌",), "latch_click", 0.3, -12),
    (("电动车",), "scooter_pass", 0.5, -16),
    (("远去的说笑",), "laughter_away", 0.1, -16),   # "走廊里远去的说笑声"也含"走廊"，排前
    (("鼓掌",), "applause", 0.1, -12),
    (("叫好",), "cheering", 0.1, -12),
    (("说笑",), "laughter", 0.1, -14),
    (("滴答声加速", "滴答加速"), "clock_fast", 0.0, -10),  # 要排在"滴答"前面
    (("钟表", "滴答"), "clock_tick", 0.0, -14),
    (("椅子",), "chair_scrape", 0.1, -14),
    (("高跟鞋",), "heels_away", 0.2, -10),          # 要排在"脚步"前面
    (("脚步",), "footsteps", 0.1, -16),
    (("鸟",), "birds", 0.2, -18),                   # 清晨的鸟叫声
    (("风",), "wind", 0.0, -18),                    # 风声
    (("夜晚小区",), "night_ambient", 0.0, -20),
    (("街道",), "street_ambient", 0.0, -20),
    (("办公室",), "office_ambient", 0.0, -22),
    (("楼道", "走廊"), "corridor_ambient", 0.0, -22),
    (("鼓点",), "ping", 0.2, -12),                  # 占位：没有鼓点素材，先拿提示音顶着
]
DEFAULT_BGM = [{"file": "audio/sfx/bgm_tense.wav", "start": 0, "gain_db": -4, "fade_in": 1.2, "fade_out": 2.5,
                "duck": {"threshold": 0.02, "ratio": 8, "attack": 25, "release": 600}}]


def rel(p: Path) -> str:
    """post.py 在 output/ 下运行，素材一律写成相对 output/ 的路径"""
    return Path(p).resolve().relative_to(h3.OUTPUT_DIR.resolve()).as_posix()


def pick(shots, spec, episode):
    """--shots 1-01:1-05 或 1-01,1-03 → 镜头列表（保持分镜顺序）"""
    ids = [s["id"] for s in shots]
    full = lambda x: x if x in ids else f"ep{episode}_{x}"
    if ":" in spec:
        a, b = (full(x) for x in spec.split(":"))
        return shots[ids.index(a):ids.index(b) + 1]
    want = {full(x) for x in spec.split(",")}
    return [s for s in shots if s["id"] in want]


def sfx_for(desc, trim=0.0):
    """audio 字段 → 音效事件。某个音效后面写 "@秒" 可指定起点，例如 "椅子挪动声@3.2、脚步声@3.6"
    （音画同出的镜头动作时间跟着台词走，音效要对上动作）。@秒 按素材原始时间写，剪掉开头 trim 秒后自动前移"""
    events, unknown = [], []
    for part in filter(None, (desc or "").replace("，", "、").split("、")):
        part, _, at = part.partition("@")
        if "背景乐" in part:
            continue
        hit = next((x for x in SFX if any(k in part for k in x[0])), None)
        if hit:
            start = max(float(at) - trim, 0) if at else hit[2]
            events.append({"file": f"audio/sfx/{hit[1]}.wav", "start": round(start, 2), "gain_db": hit[3]})
        else:
            unknown.append(part)
    return events, unknown


def decode_mono(path, sr=16000):
    """用 ffmpeg 把音频（或视频里的音轨）解码成单声道 float 数组"""
    r = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-i", str(path),
                        "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768


def env_db(x, sr=16000, hop=0.01):
    n = int(sr * hop)
    x = x[: len(x) // n * n].reshape(-1, n)
    return 20 * np.log10(np.sqrt((x ** 2).mean(axis=1)) + 1e-9)


def speech_spans(path, n_lines, hop=0.01):
    """H3 自带音轨里的说话区间 [(起, 止)]，按停顿最长的位置切成 n_lines 段（每句台词一段）。
    阈值取峰值下 20 dB（不低于 -50 dB），短于 0.3 秒的停顿算同一句；返回 (区间, 说话部分的平均 dB)"""
    e = env_db(decode_mono(path), hop=hop)
    on = e > max(e.max() - 20, -50)
    segs, start = [], None
    for i, v in enumerate(np.append(on, False)):
        if v and start is None:
            start = i
        elif not v and start is not None:
            segs.append([start, i])
            start = None
    merged = []
    for s in segs:
        if merged and (s[0] - merged[-1][1]) * hop < 0.3:
            merged[-1][1] = s[1]
        else:
            merged.append(s)
    merged = [s for s in merged if (s[1] - s[0]) * hop >= 0.12]
    if len(merged) < n_lines:
        raise SystemExit(f"{path} 只检测到 {len(merged)} 段人声，台词有 {n_lines} 句；请人工核对这一镜的声音")
    gaps = sorted(range(len(merged) - 1), key=lambda i: merged[i + 1][0] - merged[i][1], reverse=True)[: n_lines - 1]
    groups, cur = [], [merged[0][0], merged[0][1]]
    for i in range(len(merged) - 1):
        if i in gaps:
            groups.append(cur)
            cur = [merged[i + 1][0], merged[i + 1][1]]
        else:
            cur[1] = merged[i + 1][1]
    groups.append(cur)
    level = float(np.mean(e[on])) if on.any() else -60.0
    return [(a * hop, b * hop) for a, b in groups], level


def native_clip(shot, clip, trim=0.0, lines=None):
    """音画同出：台词用 H3 自带音轨，字幕按实际说话时间对齐，人声统一到 DIALOGUE_DB。
    剪掉开头 trim 秒时，自带音轨从 trim 秒处开始取，字幕时间同步前移。
    lines 为空时（没有台词，或只有内心独白）只取 H3 的环境声/动作声"""
    lines = lines or []
    video = h3.OUTPUT_DIR / clip["video"]
    if not lines:                                   # 没有台词、只有环境声和动作声的镜头
        ev = {"file": clip["video"], "start": 0, "gain_db": 0}
        if trim:
            ev["seek"] = trim
        clip["audio"].append(ev)
        print(f"[{shot['id']}] 音画同出：只有环境声/动作声，直接用 H3 音轨")
        return clip
    spans, level = speech_spans(video, len(lines))
    if spans[0][0] < trim:
        raise SystemExit(f"{shot['id']} 剪掉开头 {trim}s 会切掉台词（人声从 {spans[0][0]:.2f}s 开始）")
    # 音量：把画面内台词的人声统一拉到 DIALOGUE_DB（后期配音的台词大约也在这个响度）。
    # 不能向本句 TTS 看齐——不同音色的 TTS 本身响度就差很多（2-03 老公的 TTS 偏轻，结果比别的台词轻 10 dB）。
    # 画外台词不参与计算，保持比画面内的人稍轻，听起来像隔着门
    e = env_db(decode_mono(video))
    def span_level(a, b):
        seg = e[int(a * 100):int(b * 100)]
        return float(np.mean(seg[seg > seg.max() - 20]))
    levels = [span_level(a, b) for (a, b), l in zip(spans, lines) if l.get("kind") != "画外"] or \
             [span_level(a, b) for a, b in spans]
    gain = float(np.clip(DIALOGUE_DB - max(levels), -12, 12))
    dur = shot.get("duration", 5) - trim
    spans = [(a - trim, b - trim) for a, b in spans]
    for k, (line, (a, b)) in enumerate(zip(lines, spans)):
        if line.get("hide"):
            continue
        nxt = spans[k + 1][0] if k + 1 < len(spans) else dur
        clip["subtitles"].append({"start": round(max(a - 0.05, 0), 2), "end": round(min(b + HOLD, nxt), 2),
                                  "text": line["text"], "style": "dialogue"})
    ev = {"file": clip["video"], "start": 0, "gain_db": round(gain, 1)}
    if trim:
        ev["seek"] = trim
    clip["audio"].append(ev)
    print(f"[{shot['id']}] 音画同出：人声 {[(round(a, 2), round(b, 2)) for a, b in spans]}（剪完后的时间），"
          f"音量补偿 {gain:+.1f} dB" + (f"，剪掉开头 {trim}s" if trim else ""))
    return clip


def ffmpeg(args):
    """在 output/ 下运行 ffmpeg（素材都用相对 output/ 的路径）"""
    r = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-hide_banner", "-loglevel", "error"] + args,
                       cwd=h3.OUTPUT_DIR, capture_output=True)
    if r.returncode:
        raise SystemExit("ffmpeg 失败：" + r.stderr.decode("utf-8", "replace")[-800:])


def placeholder_video(shot):
    """H3 视频还没生成时的占位画面：深灰蓝底 + 镜头 id/节点/场景，输出 output/_placeholder/<镜头id>.mp4。
    只写 _placeholder/ 目录，绝不覆盖 output/ 里的真实素材"""
    from PIL import Image, ImageDraw, ImageFont
    from post import FONT                                  # 和字幕渲染用同一个字体文件
    dur = shot.get("duration", 5)
    ph = h3.OUTPUT_DIR / "_placeholder"
    ph.mkdir(exist_ok=True)
    if (ph / f"{shot['id']}.mp4").exists():
        return
    img = Image.new("RGB", (1344, 768), (34, 40, 54))
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, 72)
    d.text(((1344 - d.textlength(shot["id"], font=f)) / 2, 190), shot["id"], font=f, fill=(235, 235, 235))
    f2 = ImageFont.truetype(FONT, 34)
    info = f"占位画面（视频待生成）　节点 {shot.get('node') or '-'}　{dur}s"
    d.text(((1344 - d.textlength(info, font=f2)) / 2, 300), info, font=f2, fill=(170, 180, 200))
    scene = (shot.get("scene") or "")[:80]
    for j, l in enumerate([scene[i:i + 34] for i in range(0, len(scene), 34)]):
        d.text((120, 400 + j * 52), l, font=f2, fill=(140, 150, 170))
    img.save(ph / f"{shot['id']}.png")
    ffmpeg(["-loop", "1", "-i", f"_placeholder/{shot['id']}.png", "-t", f"{dur}", "-r", "24",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an", f"_placeholder/{shot['id']}.mp4"])


def render_post_video(shot, shots_by_id):
    """后期镜头的画面：reuse_clip 复用单个镜头，reuse 是闪回蒙太奇，其余为黑屏片尾卡。
    输出 output/<镜头id>.mp4（无声），之后和 H3 镜头一样走字幕、调色、混音"""
    dur, out = shot.get("duration", 5), f"{shot['id']}.mp4"
    reuse_clip = shot.get("reuse_clip")
    if reuse_clip:
        ffmpeg(["-ss", str(reuse_clip.get("trim", 0)), "-i", f"{reuse_clip['video']}.mp4",
                "-t", str(dur), "-an", "-vf", f"fps=24,scale=1344:768,setsar=1,tpad=stop_mode=clone:stop_duration={dur}",
                "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", out])
        return out
    reuse = shot.get("reuse") or []
    if not reuse:
        ffmpeg(["-f", "lavfi", "-i", f"color=c=black:s=1344x768:r=24:d={dur}", "-c:v", "libx264", "-pix_fmt", "yuv420p", out])
        return out
    win = dur / len(reuse)
    frags = shot.get("fragments") or []
    args, parts = [], []
    for i, rid in enumerate(reuse):
        src = shots_by_id[rid]
        start = 1.0
        lines = [l for l in src.get("lines") or [] if l.get("kind") != "内心"]
        if src.get("native_audio") and lines:
            # 取这段素材里说出对应台词碎片的那一截（没对上就取第一句），让画面里的人正在开口
            spans, _ = speech_spans(h3.OUTPUT_DIR / f"{rid}.mp4", len(lines))
            frag = frags[i]["text"].rstrip("。！？…") if i < len(frags) else ""
            k = next((j for j, l in enumerate(lines) if frag and frag in l["text"]), 0)
            a, b = spans[k]
            start = max(min((a + b) / 2 - win / 2, 5.0 - win), 0)
        args += ["-ss", f"{start:.2f}", "-t", f"{win:.3f}", "-i", f"{rid}.mp4"]
        parts.append(f"[{i}:v]fps=24,scale=1344:768,setsar=1,fade=t=in:st=0:d=0.12:color=white[v{i}]")
    parts.append("".join(f"[v{i}]" for i in range(len(reuse))) + f"concat=n={len(reuse)}:v=1:a=0[v]")
    ffmpeg(args + ["-filter_complex", ";".join(parts), "-map", "[v]", "-c:v", "libx264", "-crf", "16",
                   "-pix_fmt", "yuv420p", out])
    return out


def post_extras(shot, clip):
    """后期镜头的字幕和声音：蒙太奇的台词碎片（带回声、每段一句），片尾卡的大标题和小字。返回新计费字符数"""
    billed, dur = 0, shot.get("duration", 5)
    frags = shot.get("fragments") or []
    win = dur / max(len(shot.get("reuse") or frags), 1)     # 占位黑场（reuse 缺失）时碎片也按时间铺开
    for i, f in enumerate(frags):
        path, _, paid = tts_client.speak_cached(f["text"], f["who"], f.get("emotion"))
        billed += len(f["text"]) if paid else 0
        clip["audio"].append({"file": rel(path), "start": round(i * win + 0.05, 2), "gain_db": -3, "echo": True})
        clip["subtitles"].append({"start": round(i * win, 2), "end": round((i + 1) * win, 2), "text": f["text"], "style": "dialogue"})
    if not shot.get("reuse"):
        clip["grade"] = False
        title, _, small = (shot.get("subtitle") or "").partition("\n")
        if title:
            clip["subtitles"].append({"start": 0.8, "end": shot.get("title_end", dur), "text": title, "style": "title"})
        if small:
            clip["subtitles"].append({"start": 2.5, "end": shot.get("card_end", dur), "text": small, "style": "card"})
    return billed


def card_extras(shot, clip):
    """黑屏清单卡（card_lines：逐行叠加，每行出现时一声鼓点，最后一行停留到镜头结束）
    和法条卡（card_law：多行条文，build_nodes 按结局展开 by_ending 时写入）"""
    dur = shot.get("duration", 5)
    items = shot.get("card_lines") or []
    n = len(items)
    for i, item in enumerate(items):
        text, when = (item["text"], item.get("when")) if isinstance(item, dict) else (item, None)
        if when:                                             # 条件条目照常渲染，行尾标注条件
            text += "（变体 " + "、".join(f"{a}={b}" for a, b in when.items()) + "）"
        t0 = round(0.6 + i * 0.7, 2)
        dy = int((i - (n - 1) / 2) * 66)                     # 整块居中，逐行向下叠加（post.py 的 dy 行偏移）
        clip["subtitles"].append({"start": t0, "end": dur, "text": text, "style": "list", "dy": dy})
        clip["audio"].append({"file": "audio/sfx/ping.wav", "start": t0, "gain_db": -12})   # 鼓点占位：提示音
    if shot.get("card_law"):
        clip["subtitles"].append({"start": 0.5, "end": dur, "text": shot["card_law"], "style": "law"})


def pick_lines(lines, placeholder):
    """台词列表 → (台词, when条件或None)。占位预览里带 when 的条件变体每组只取第一个（审片用），
    返回的 when 用来在字幕旁加一行小字标注"""
    if not placeholder:
        return [(l, None) for l in lines]
    out, seen = [], set()
    for l in lines:
        w = l.get("when")
        if w:
            g = tuple(sorted(w))                             # 同一条件的不同取值算一组
            if g in seen:
                continue
            seen.add(g)
        out.append((l, w))
    return out


def build_clip(shot, trim=0.0, placeholder=False):
    clip = {"video": f"{shot['id']}.mp4", "look": shot.get("look") or "neutral", "subtitles": [], "audio": []}
    if placeholder:
        clip["video"] = f"_placeholder/{shot['id']}.mp4"     # 占位画面（placeholder_video 已生成）
    if trim:
        clip["trim"] = trim
    if shot.get("subtitle") and shot.get("type") != "post":
        clip["subtitles"].append({"start": 0.0, "end": PLACE_SEC, "text": shot["subtitle"], "style": "place"})
    caption = shot.get("caption") or []
    if isinstance(caption, str):
        caption = [caption]
    caption_text = "\n".join(item["text"] if isinstance(item, dict) else item for item in caption)
    if caption_text:
        clip["subtitles"].append({"start": 3.2, "end": shot.get("duration", 5),
                                  "text": caption_text, "style": "caption"})

    t, billed = LEAD_IN, 0
    dub_starts = shot.get("dub_starts") or []
    lines = pick_lines(shot.get("lines") or [], placeholder)
    if shot.get("hold"):
        clip["hold"] = shot["hold"]
    if shot.get("type") == "post":
        billed += post_extras(shot, clip)
    card_extras(shot, clip)
    if shot.get("native_audio") and not placeholder:
        # 画面里/画外的台词由 H3 生成（与 run_episode.build_prompt 的规则一致）；
        # 内心独白、旁白仍后期配音，和 H3 的环境声叠在一起。
        # 占位画面没有 H3 音轨，不能跑 speech_spans：全部台词都走 TTS 后期配音
        def by_h3(l):
            return (l.get("kind") != "内心" and l.get("dub") != "post"
                    and (l.get("kind") == "画外" or l["who"] in shot["characters"]))
        spoken = [l for l, _ in lines if by_h3(l)]
        lines = [(l, w) for l, w in lines if not by_h3(l)]
        if spoken and lines:
            raise SystemExit(f"{shot['id']} 同时有 H3 对白和后期配音（内心/旁白），时间不好排，请拆镜")
        if not shot.get("mute_native_audio"):
            native_clip(shot, clip, trim, spoken)
    for k, (line, when) in enumerate(lines):
        if k < len(dub_starts):
            t = float(dub_starts[k])
        path, sec, paid = tts_client.speak_cached(line["text"], line["who"], line.get("emotion"))
        billed += len(line["text"]) if paid else 0
        style = "narration" if line["who"] == "旁白" else "inner" if line.get("kind") == "内心" else "dialogue"
        nxt = t + sec + GAP
        end = min(t + sec + HOLD, nxt if k + 1 < len(lines) else shot.get("duration", 5))
        clip["subtitles"].append({"start": round(t, 2), "end": round(end, 2), "text": line["text"], "style": style})
        if when:                                             # 条件变体：旁边加一行小字标注，避免审片时看不懂
            cond = "、".join(f"{a}={b}" for a, b in when.items())
            clip["subtitles"].append({"start": round(t, 2), "end": round(end, 2),
                                      "text": f"变体 {cond}", "style": "place"})
        clip["audio"].append({"file": rel(path), "start": round(t, 2)})
        t = nxt

    if shot.get("card_lines"):
        events, unknown = [], []          # 清单卡的音效就是逐行鼓点（card_extras 已排），不再按 audio 描述匹配
    elif shot.get("native_sfx") and not placeholder:
        events, unknown = [], []          # 占位画面是静音的，H3 自带的音效也没有，照常按 audio 描述配音效
    else:
        events, unknown = sfx_for(shot.get("audio"), trim)
    clip["audio"] += events
    return clip, billed, unknown


def merge(clip, extra):
    for k, v in extra.items():
        if k in ("subtitles", "audio"):
            clip[k] = clip.get(k, []) + v
        else:
            clip[k] = v
    return clip


def clip_seconds(video, trim=0.0, cut=0.0):
    """片段实际时长（H3 的 5 秒镜头实际是 5.17 秒，6 秒是 6.59 秒），用来排背景乐"""
    import cv2
    cwd = os.getcwd()
    os.chdir(h3.OUTPUT_DIR)                          # OpenCV 打不开中文路径
    try:
        cap = cv2.VideoCapture(video)
        n, fps = cap.get(cv2.CAP_PROP_FRAME_COUNT), cap.get(cv2.CAP_PROP_FPS)
        cap.release()
    finally:
        os.chdir(cwd)
    seconds = n / fps - trim
    if cut:
        seconds = min(seconds, cut)
    return seconds


def bgm_by_segment(clips, segs, table):
    """按段落切换背景乐：table = {"1": "bgm_tense", "2": "bgm_sad"}，相邻同曲目的段合并成一条，段与段之间交叉淡变"""
    out, t = [], 0.0
    for clip, seg in zip(clips, segs):
        dur = clip_seconds(clip["video"], clip.get("trim", 0), clip.get("cut", 0)) + clip.get("hold", 0)
        name = table.get(str(seg), DEFAULT_BGM[0]["file"].split("/")[-1][:-4])
        if out and out[-1]["_name"] == name:
            out[-1]["end"] = round(t + dur, 3)
        else:
            out.append(dict(DEFAULT_BGM[0], file=f"audio/sfx/{name}.wav", start=round(t, 3), end=round(t + dur, 3),
                            fade_out=2.0, _name=name))
        t += dur
    for a, b in zip(out, out[1:]):                   # 前一首多放 1 秒，和后一首的淡入叠在一起
        a["end"] = round(a["end"] + 1.0, 3)
    for b in out:
        b.pop("_name")
    return out


def build_spec(shots, ov, selected, placeholder=False):
    """把选中的镜头逐个转成时间线片段（build_timeline 和 build_nodes 共用）。
    返回 (clips, segs, 新计费字符数, 跳过列表, 占位画面个数)"""
    clips, segs, billed, skipped, n_ph = [], [], 0, [], 0
    by_id = {s["id"]: s for s in shots}
    for ep in (1, 2, 3):                                 # reuse 可能跨集引用（ep2_00-1 闪回第一集），索引合并全部分镜
        f = HERE / "shots" / f"episode{ep}.json"
        if f.exists():
            for s in json.loads(f.read_text(encoding="utf-8")):
                by_id.setdefault(s["id"], s)
    for shot in selected:
        ph = False
        if shot.get("type") == "post":
            reuse_ids = list(shot.get("reuse") or [])
            if shot.get("reuse_clip"):
                reuse_ids.append(shot["reuse_clip"]["video"])
            missing = [r for r in reuse_ids if not (h3.OUTPUT_DIR / f"{r}.mp4").exists()]
            if missing:
                if not placeholder:
                    skipped.append(f"{shot['id']}（复用的镜头还没生成：{missing}）")
                    continue
                print(f"[{shot['id']}] 复用素材未生成 {missing}，占位模式改用黑场")
                shot = {**shot, "reuse": [], "reuse_clip": None}
            render_post_video(shot, by_id)
            kind = "复用单镜头" if shot.get("reuse_clip") else ("闪回蒙太奇" if shot.get("reuse") else "黑屏片尾卡")
            print(f"[{shot['id']}] 后期镜头：{kind} 已生成画面")
        elif not (h3.OUTPUT_DIR / f"{shot['id']}.mp4").exists():
            if not placeholder:
                skipped.append(f"{shot['id']}（视频还没生成）")
                continue
            placeholder_video(shot)
            ph, n_ph = True, n_ph + 1
            print(f"[{shot['id']}] 视频还没生成，用占位画面")
        extra = dict(ov.get("shots", {}).get(shot["id"], {}))
        trim = float(extra.pop("trim", 0) or 0)          # 剪开头要在算字幕、音效时间之前知道
        clip, b, unknown = build_clip(shot, trim, placeholder=ph)
        billed += b
        if unknown:
            print(f"[{shot['id']}] 没有对应音效，已跳过：{'、'.join(unknown)}")
        clips.append(merge(clip, {k: v for k, v in extra.items() if not k.startswith("_")}))
        segs.append(shot.get("segment"))
    return clips, segs, billed, skipped, n_ph


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", type=int, default=1)
    ap.add_argument("--shots", required=True, help="1-01:1-05（区间）或 1-01,1-03（列举）")
    ap.add_argument("--out", required=True, help="成片路径，相对 output/，如 final/ep1_pilot.mp4")
    ap.add_argument("--name", required=True, help="时间线文件名后缀：shots/post_ep{N}_<name>.json")
    ap.add_argument("--placeholder", action="store_true", help="视频没生成的镜头用占位画面补齐，不再跳过")
    args = ap.parse_args()

    shots = json.loads((HERE / "shots" / f"episode{args.episode}.json").read_text(encoding="utf-8"))
    ov_file = HERE / "shots" / f"post_overrides_ep{args.episode}.json"
    ov = json.loads(ov_file.read_text(encoding="utf-8")) if ov_file.exists() else {}

    clips, segs, billed, skipped, n_ph = build_spec(shots, ov, pick(shots, args.shots, args.episode),
                                                    placeholder=args.placeholder)

    if not clips:
        raise SystemExit("没有可用的镜头：" + "；".join(skipped))
    if "bgm" in ov:
        bgm = ov["bgm"]
    elif "bgm_by_segment" in ov:
        bgm = bgm_by_segment(clips, segs, ov["bgm_by_segment"])
    else:
        bgm = DEFAULT_BGM
    spec = {
        "out": args.out,
        "default_look": "neutral",
        "bgm": bgm,
        "tables": ov.get("tables", {}),
        "clips": clips,
    }
    dst = HERE / "shots" / f"post_ep{args.episode}_{args.name}.json"
    dst.write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"时间线 {len(clips)} 个片段 -> {dst.relative_to(HERE.parent)}；配音新计费 {billed} 个字符"
          + (f"；占位画面 {n_ph} 个" if n_ph else ""))
    for s in skipped:
        print("  跳过", s)


if __name__ == "__main__":
    main()
