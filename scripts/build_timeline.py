#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
分镜 → 后期时间线：把 shots/episode{N}.json 的一段镜头转成 post.py 能读的时间线 JSON

  python build_timeline.py --shots 1-01:1-05 --out final/ep1_pilot.mp4 --name pilot
      → shots/post_ep1_pilot.json，然后 python post.py shots/post_ep1_pilot.json

- 视频：output/<镜头id>.mp4（没下载的镜头跳过并提示）；色调取镜头的 look
- 台词：逐句配音走 tts_client.speak_cached（和 lint_lines.py 共用缓存，预检过的台词不再计费），
  第一句从 LEAD_IN 开口、换人停 GAP；内心独白用 inner 样式，旁白用 narration，其余用 dialogue
- 场景字幕：镜头的 subtitle → place 样式，显示 0–3 秒
- 音效：按 audio 字段里的关键词对应 output/audio/sfx/*.wav；背景乐统一在整段铺 bgm
- 手工补充（排名表、屏幕四角坐标、音量微调）写在 shots/post_overrides_ep{N}.json：
  顶层 tables / bgm 直接采用；shots.<镜头id> 里 subtitles、audio 追加，其余键覆盖
"""

import argparse
import json
import sys
from pathlib import Path

import h3_client as h3
import tts_client
from lint_lines import GAP, LEAD_IN

sys.stdout.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
HOLD = 0.3          # 字幕在配音结束后多停留一会儿
PLACE_SEC = 3.0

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


def sfx_for(desc):
    events, unknown = [], []
    for part in filter(None, (desc or "").replace("，", "、").split("、")):
        if "背景乐" in part:
            continue
        hit = next((x for x in SFX if any(k in part for k in x[0])), None)
        if hit:
            events.append({"file": f"audio/sfx/{hit[1]}.wav", "start": hit[2], "gain_db": hit[3]})
        else:
            unknown.append(part)
    return events, unknown


def build_clip(shot):
    clip = {"video": f"{shot['id']}.mp4", "look": shot.get("look") or "neutral", "subtitles": [], "audio": []}
    if shot.get("subtitle"):
        clip["subtitles"].append({"start": 0.0, "end": PLACE_SEC, "text": shot["subtitle"], "style": "place"})

    t, billed = LEAD_IN, 0
    lines = shot.get("lines") or []
    for k, line in enumerate(lines):
        path, sec, paid = tts_client.speak_cached(line["text"], line["who"])
        billed += len(line["text"]) if paid else 0
        style = "narration" if line["who"] == "旁白" else "inner" if line.get("kind") == "内心" else "dialogue"
        nxt = t + sec + GAP
        end = min(t + sec + HOLD, nxt if k + 1 < len(lines) else shot.get("duration", 5))
        clip["subtitles"].append({"start": round(t, 2), "end": round(end, 2), "text": line["text"], "style": style})
        clip["audio"].append({"file": rel(path), "start": round(t, 2)})
        t = nxt

    events, unknown = sfx_for(shot.get("audio"))
    clip["audio"] += events
    return clip, billed, unknown


def merge(clip, extra):
    for k, v in extra.items():
        if k in ("subtitles", "audio"):
            clip[k] = clip.get(k, []) + v
        else:
            clip[k] = v
    return clip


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

    clips, billed, skipped = [], 0, []
    for shot in pick(shots, args.shots, args.episode):
        if shot.get("type") != "h3":
            skipped.append(f"{shot['id']}（后期镜头，暂不支持）")
            continue
        if not (h3.OUTPUT_DIR / f"{shot['id']}.mp4").exists():
            skipped.append(f"{shot['id']}（视频还没生成）")
            continue
        clip, b, unknown = build_clip(shot)
        billed += b
        if unknown:
            print(f"[{shot['id']}] 没有对应音效，已跳过：{'、'.join(unknown)}")
        clips.append(merge(clip, ov.get("shots", {}).get(shot["id"], {})))

    if not clips:
        raise SystemExit("没有可用的镜头：" + "；".join(skipped))
    spec = {
        "out": args.out,
        "default_look": "neutral",
        "bgm": ov.get("bgm", DEFAULT_BGM),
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
