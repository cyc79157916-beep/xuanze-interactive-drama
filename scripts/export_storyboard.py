#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 shots/episode{N}.json 导出成给人审阅的 `第N集-分镜脚本.md`（JSON 是唯一数据源，md 每次整份重写）。

  python scripts/export_storyboard.py --episode 2
  python scripts/export_storyboard.py --episode 3

按 story.json 的节点分组：每个节点一张表，表头写节点标题、预算时长、实际镜头时长；
带条件的台词标出"【条件】"，后期配音的标出"（后期配音）"，选择点前的定格镜头标出"定格→选择X"。
"""

import argparse
import json
import re
import sys
from collections import OrderedDict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
LOOK = {"cool": "冷白", "warm": "暖黄", "neutral": "日光", "night": "夜"}
CN = {"drink": "喝酒", "drive": "开车", "tea": "茶叶", "report": "报告", "line": "线", "ending": "结局"}
VAL = {"line": {"D": "刷单线", "Q": "清白线", "S": "卖信息线"}}


def cond(when):
    if not when:
        return ""
    parts = []
    for k, v in when.items():
        parts.append(f"{CN.get(k, k)}={VAL.get(k, {}).get(v, v)}")
    return "【" + "，".join(parts) + "】"


def say(l):
    who = l["who"] + (f"·{l['kind']}" if l.get("kind") else "")
    tail = "（后期配音）" if l.get("dub") == "post" or l.get("kind") == "内心" else ""
    out = f"{cond(l.get('when'))}（{who}）{l['text']}{tail}"
    if l.get("tone"):
        out += f"<br>　语气：{l['tone']}"
    return out


def row(s):
    tags = []
    if s.get("type") == "post":
        tags.append("后期镜头")
    if s.get("native_audio"):
        tags.append("音画同出" + ("·动作声" if s.get("native_sfx") else ""))
    if s.get("scene_refs"):
        tags.append("场景参考：" + "、".join(r["from"].replace(".mp4", "") for r in s["scene_refs"]))
    if s.get("batch"):
        tags.append("先拍（定场镜头）")
    if s.get("also_in"):
        tags.append("共用：" + "、".join(s["also_in"]))
    if s.get("slot"):
        tags.append("插入位置：" + "、".join(f"{k} 第{v}镜之后" for k, v in s["slot"].items()))
    if s.get("freeze_for"):
        tags.append("结尾定格→选择" + s["freeze_for"])
    pic = s.get("scene", "") + (f"（{LOOK[s['look']]}）" if s.get("look") in LOOK else "") + "".join(f"**〔{t}〕**" for t in tags)
    lines = [say(l) for l in s.get("lines") or []]
    if s.get("audio"):
        lines.append("〔" + re.sub(r"@[0-9.]+", "", s["audio"]) + "〕")
    extra = []
    if s.get("subtitle"):
        extra.append("字幕：" + s["subtitle"].replace("\n", " ／ "))
    if s.get("overlay"):
        extra.append("叠加：" + s["overlay"])
    cap = s.get("caption")
    if cap:
        if isinstance(cap, list):
            extra.append("字幕卡：" + "；".join(cond(c.get("when")) + c["text"] for c in cap))
        else:
            extra.append("字幕卡：" + cap.replace("\n", " ／ "))
    if s.get("card_lines"):
        extra.append("清单：" + " ／ ".join(cond(c.get("when")) + c["text"] if isinstance(c, dict) else c for c in s["card_lines"]))
    if s.get("reuse"):
        extra.append("复用：" + "、".join(r.split("_", 1)[1] for r in s["reuse"]))
    if s.get("reuse_clip"):
        extra.append("复用镜头：" + json.dumps(s["reuse_clip"], ensure_ascii=False))
    if s.get("montage"):
        extra.append("拼接：" + s["montage"])
    if s.get("by_ending"):
        extra.append("按结局：" + "<br>".join(f"{k} {v['law'].replace(chr(10), '；')}｜{v['narration']}" for k, v in s["by_ending"].items()))
    cam = s.get("camera", "后期") + f"（{s['duration']} 秒）"
    return (f"| {s['id'].split('_', 1)[1]} | {cam} | {pic} | {'<br>'.join(lines) or '—'} | "
            f"{'<br>'.join(extra) or '—'} | {'、'.join(s.get('characters') or []) or '—'} |")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", type=int, required=True)
    a = ap.parse_args()
    shots = json.loads((ROOT / "scripts" / "shots" / f"episode{a.episode}.json").read_text(encoding="utf-8"))
    story = json.loads((ROOT / "scripts" / "shots" / "story.json").read_text(encoding="utf-8"))["nodes"]

    by_node = OrderedDict()
    for s in shots:
        by_node.setdefault(s["node"], []).append(s)
    h3 = [s for s in shots if s["type"] == "h3"]
    h3_sec = sum(s["duration"] for s in h3)
    cn = {1: "一", 2: "二", 3: "三"}[a.episode]
    title = {2: "诱惑", 3: "代价"}[a.episode]
    out = [f"# 《冲刺的代价》第{cn}集《{title}》—— 分镜脚本", "",
           "> **状态**：待审阅（本轮不生成视频，MiniMax 额度恢复后再按段生产）",
           f"> **数据源**：`scripts/shots/episode{a.episode}.json`（本文件由 `scripts/export_storyboard.py` 整份生成，要改请改 JSON 或告诉我镜号）",
           f"> **规模**：{len(shots)} 镜，其中 H3 镜头 {len(h3)} 个共 {h3_sec} 秒（约 {h3_sec * 32.6 / 1000:.1f}M token），后期镜头 {len(shots) - len(h3)} 个",
           "> **剧本**：`剧本定稿-互动版.md`　**剧情图**：`scripts/shots/story.json`　**检查**：`python scripts/story_check.py --shots`",
           "> **台词时长**：全部用选定音色预检过（`python scripts/lint_lines.py --episode %d`），每镜台词都装得进镜头时长" % a.episode, "",
           "**通用规则**（同第一集，详见 skill `drama-shot-production`）：画面里有人说话的镜头用音画同出，嘴型由 H3 生成；"
           "按观众选择变化的变体台词（标【条件】）一律后期配音，所以这些镜头里说话的人要么在画外、要么背对镜头；"
           "屏幕、手机上的字全部后期贴图；单人镜头写“画面里只有他／她一个人”；每个新场景先拍定场镜头，其余镜头拿它当场景参考。", "",
           "**镜头号**：`ep{N}_{节点}-{序号}`，如 `ep2_01-3`。节点见各表标题。", ""]
    seg_sec = {}
    for node, items in by_node.items():
        sec = sum(s["duration"] for s in items)
        n = story.get(node, {})
        out += [f"## {node}　{n.get('title', '')}",
                f"预算 {n.get('sec', '—')} 秒 ｜ 本节点镜头 {len(items)} 个、共 {sec} 秒（H3 {sum(s['duration'] for s in items if s['type'] == 'h3')} 秒）", "",
                "| 镜 | 镜头（时长） | 画面 | 台词／声音 | 字幕·叠加·备注 | 人物 |", "|---|---|---|---|---|---|"]
        out += [row(s) for s in items]
        out.append("")
    (ROOT / f"第{cn}集-分镜脚本.md").write_text("\n".join(out), encoding="utf-8")
    print(f"第{cn}集-分镜脚本.md：{len(by_node)} 个节点，{len(shots)} 镜")


if __name__ == "__main__":
    main()
