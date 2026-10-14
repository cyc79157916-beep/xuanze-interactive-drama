#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
分镜 → 后期时间线：把 shots/episode{N}.json 的一段镜头转成 post.py 能读的时间线 JSON

  python build_timeline.py --shots 1-01:1-05 --out final/ep1_pilot.mp4 --name pilot
      → shots/post_ep1_pilot.json，然后 python post.py shots/post_ep1_pilot.json

- 视频：output/<镜头id>.mp4（没下载的镜头跳过并提示）；色调取镜头的 look
- 台词：逐句配音走 tts_client.speak_cached（和 lint_lines.py 共用缓存，预检过的台词不再计费），
  第一句从 LEAD_IN 开口、换人停 GAP；内心独白用 inner 样式，旁白用 narration，其余用 dialogue
- 音画同出镜头（native_audio）：不叠配音，直接用 H3 自带音轨；字幕按音轨里检测到的说话区间对齐
- 场景字幕：镜头的 subtitle → place 样式，显示 0–3 秒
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

# 关键词 → (音效文件, 起点秒, 音量 dB)；"背景乐" 由整段 bgm 负责
SFX = [
    (("鼠标", "点击"), "click", 0.15, -8),
    (("心跳",), "heartbeat", 0.0, -14),
    (("敲",), "knock", 0.2, -8),
    (("叮", "提示音"), "ping", 0.2, -10),
    (("铃",), "phone_ring", 0.2, -10),
    (("关门", "摔门"), "door_slam", 0.2, -12),
    (("椅子",), "chair_scrape", 0.1, -14),
    (("高跟鞋",), "heels_away", 0.2, -10),       # 要排在"脚步"前面
    (("脚步",), "footsteps", 0.1, -16),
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


def build_clip(shot, trim=0.0):
    clip = {"video": f"{shot['id']}.mp4", "look": shot.get("look") or "neutral", "subtitles": [], "audio": []}
    if trim:
        clip["trim"] = trim
    if shot.get("subtitle"):
        clip["subtitles"].append({"start": 0.0, "end": PLACE_SEC, "text": shot["subtitle"], "style": "place"})

    t, billed = LEAD_IN, 0
    lines = shot.get("lines") or []
    if shot.get("native_audio"):
        # 画面里/画外的台词由 H3 生成；内心独白仍后期配音，和 H3 的环境声叠在一起
        spoken = [l for l in lines if l.get("kind") != "内心"]
        lines = [l for l in lines if l.get("kind") == "内心"]
        if spoken and lines:
            raise SystemExit(f"{shot['id']} 同时有 H3 对白和内心独白，时间不好排，请拆镜")
        native_clip(shot, clip, trim, spoken)
    for k, line in enumerate(lines):
        path, sec, paid = tts_client.speak_cached(line["text"], line["who"], line.get("emotion"))
        billed += len(line["text"]) if paid else 0
        style = "narration" if line["who"] == "旁白" else "inner" if line.get("kind") == "内心" else "dialogue"
        nxt = t + sec + GAP
        end = min(t + sec + HOLD, nxt if k + 1 < len(lines) else shot.get("duration", 5))
        clip["subtitles"].append({"start": round(t, 2), "end": round(end, 2), "text": line["text"], "style": style})
        clip["audio"].append({"file": rel(path), "start": round(t, 2)})
        t = nxt

    events, unknown = ([], []) if shot.get("native_sfx") else sfx_for(shot.get("audio"), trim)
    clip["audio"] += events
    return clip, billed, unknown


def merge(clip, extra):
    for k, v in extra.items():
        if k in ("subtitles", "audio"):
            clip[k] = clip.get(k, []) + v
        else:
            clip[k] = v
    return clip


def clip_seconds(video, trim=0.0):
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
    return n / fps - trim


def bgm_by_segment(clips, segs, table):
    """按段落切换背景乐：table = {"1": "bgm_tense", "2": "bgm_sad"}，相邻同曲目的段合并成一条，段与段之间交叉淡变"""
    out, t = [], 0.0
    for clip, seg in zip(clips, segs):
        dur = clip_seconds(clip["video"], clip.get("trim", 0))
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", type=int, default=1)
    ap.add_argument("--shots", required=True, help="1-01:1-05（区间）或 1-01,1-03（列举）")
    ap.add_argument("--out", required=True, help="成片路径，相对 output/，如 final/ep1_pilot.mp4")
    ap.add_argument("--name", required=True, help="时间线文件名后缀：shots/post_ep{N}_<name>.json")
    args = ap.parse_args()

    shots = json.loads((HERE / "shots" / f"episode{args.episode}.json").read_text(encoding="utf-8"))
    ov_file = HERE / "shots" / f"post_overrides_ep{args.episode}.json"
    ov = json.loads(ov_file.read_text(encoding="utf-8")) if ov_file.exists() else {}

    clips, segs, billed, skipped = [], [], 0, []
    for shot in pick(shots, args.shots, args.episode):
        if shot.get("type") != "h3":
            skipped.append(f"{shot['id']}（后期镜头，暂不支持）")
            continue
        if not (h3.OUTPUT_DIR / f"{shot['id']}.mp4").exists():
            skipped.append(f"{shot['id']}（视频还没生成）")
            continue
        extra = dict(ov.get("shots", {}).get(shot["id"], {}))
        trim = float(extra.pop("trim", 0) or 0)          # 剪开头要在算字幕、音效时间之前知道
        clip, b, unknown = build_clip(shot, trim)
        billed += b
        if unknown:
            print(f"[{shot['id']}] 没有对应音效，已跳过：{'、'.join(unknown)}")
        clips.append(merge(clip, {k: v for k, v in extra.items() if not k.startswith("_")}))
        segs.append(shot.get("segment"))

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
    print(f"时间线 {len(clips)} 个片段 -> {dst.relative_to(HERE.parent)}；配音新计费 {billed} 个字符")
    for s in skipped:
        print("  跳过", s)


if __name__ == "__main__":
    main()
