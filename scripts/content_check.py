#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检查全部观看路径实际使用的节点内容，而不只检查路由和文件存在。"""

import json
import os
import sys
from collections import defaultdict

import cv2
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHOTS_DIR = ROOT / "scripts" / "shots"
OUT = ROOT / "output"
sys.stdout.reconfigure(encoding="utf-8")

STORY = json.loads((SHOTS_DIR / "story.json").read_text(encoding="utf-8"))
NODES = STORY["nodes"]
SHOTS = {}
for ep in (1, 2, 3):
    for shot in json.loads((SHOTS_DIR / f"episode{ep}.json").read_text(encoding="utf-8")):
        SHOTS.setdefault(shot["id"], []).append({**shot, "episode": ep})

SPECS = {}
for path in SHOTS_DIR.glob("post_ep*.json"):
    spec = json.loads(path.read_text(encoding="utf-8"))
    if "out" in spec:
        SPECS[spec["out"]] = (path, spec)

REQUIRED_TEXT = {
    "e2_02": ["考虑得怎么样了", "5个配合户", "把客户资料发我"],
    "e2_02a": ["68户"],
    "e2_03D": ["片区客户资料.xlsx 已发送"],
    "e2_03Qc": ["300条"],
    "e2_05b": ["达到80就是醉驾，要追究刑事责任。"],
    "e3_7": ["500余条交易信息"],
    "e3_8": ["500余条交易信息", "欺骗组织，依规从重给予纪律处分", "结局⑧　错上加错"],
}


def matches(when, state):
    return not when or all(state.get(key) == value for key, value in when.items())


def resolve(target, state):
    if not isinstance(target, list):
        return target
    return next(rule["to"] for rule in target if matches(rule.get("when"), state))


def video_for(node_id, node, state):
    if node_id == "e1":
        return "final/ep1_full.mp4"
    if node_id == "e3_law":
        number = "①②③④⑤⑥⑦⑧⑨".index(state["ending"]) + 1
        return f"final/ep3_e3_law__{number}.mp4"
    variants = node.get("variants") or []
    suffix = "__" + "_".join(f"{key}{state[key]}" for key in variants) if variants else ""
    return f"final/ep{node['ep']}_{node_id}{suffix}.mp4"


def content_text(spec):
    texts = [sub["text"] for clip in spec["clips"] for sub in clip.get("subtitles", [])]
    for clip in spec["clips"]:
        for screen in clip.get("screens", []):
            if "notice" in screen:
                texts.append(screen["notice"].get("text", ""))
            if "chat" in screen:
                texts.extend(message["text"] for message in screen["chat"].get("messages", []))
    return texts


def conditional_captions(shot, state):
    caption = shot.get("caption") or []
    if isinstance(caption, str):
        caption = [caption]
    return [item["text"] if isinstance(item, dict) else item for item in caption
            if not isinstance(item, dict) or matches(item.get("when"), state)]


def main():
    problems = []
    used = {}
    path_count = 0

    def visit(node_id, state):
        nonlocal path_count
        while node_id:
            node = NODES[node_id]
            if node.get("ending"):
                state = {**state, "ending": node["ending"]}
            if node.get("type") == "router":
                node_id = resolve(node["next"], state)
                continue
            if node.get("type") == "choice":
                for option in node["options"]:
                    next_state = {**state, **option.get("set", {})}
                    visit(resolve(option["to"], next_state), next_state)
                return
            rel = video_for(node_id, node, state)
            used[rel] = (node_id, state)
            node_id = resolve(node["next"], state)
        path_count += 1

    visit(STORY["start"], dict(STORY["state"]))
    if path_count != 64:
        problems.append(f"路径数异常：{path_count}")
    if len(used) != 68:
        problems.append(f"正式路径应使用 68 条视频，实际 {len(used)}")

    for rel, (node_id, state) in used.items():
        if rel not in SPECS:
            problems.append(f"缺少时间线：{rel}")
            continue
        spec_path, spec = SPECS[rel]
        if not (OUT / rel).exists():
            problems.append(f"缺少正式视频：{rel}")
        elif (OUT / rel).stat().st_mtime + 1 < spec_path.stat().st_mtime:
            problems.append(f"正式视频落后于时间线，需要重渲：{rel}")
        if not spec["clips"]:
            problems.append(f"空时间线：{spec_path.name}")
        texts = content_text(spec)
        joined = "\n".join(texts)
        for clip in spec["clips"]:
            if clip["video"].startswith("_placeholder"):
                problems.append(f"仍有占位画面：{spec_path.name} {clip['video']}")
            cwd = os.getcwd()
            os.chdir(OUT)
            try:
                cap = cv2.VideoCapture(clip["video"])
                fps = cap.get(cv2.CAP_PROP_FPS)
                seconds = cap.get(cv2.CAP_PROP_FRAME_COUNT) / fps if fps else 0
                cap.release()
            finally:
                os.chdir(cwd)
            seconds = seconds - clip.get("trim", 0) + clip.get("hold", 0)
            for sub in clip.get("subtitles", []):
                if sub["end"] <= sub["start"]:
                    problems.append(f"字幕时间无效：{spec_path.name} {sub['text']} {sub['start']}–{sub['end']}")
                elif seconds and (sub["start"] >= seconds or sub["end"] > seconds + 0.25):
                    problems.append(f"字幕超出片段：{spec_path.name} {sub['text']} {sub['start']}–{sub['end']} / {seconds:.2f}s")
        for required in REQUIRED_TEXT.get(node_id, []):
            if required not in joined:
                problems.append(f"{spec_path.name} 缺少关键内容：{required}")

        for forbidden in ["超过80就是醉驾", "罪加一等", "欺骗组织、拒不认罪", "替王姐违规办事", "自付餐费", "××党建工作部", "××纪委"]:
            if forbidden in joined:
                problems.append(f"{spec_path.name} 仍含已废止内容：{forbidden}")
        if node_id == "e3_end" and any(text in joined for text in ["××", "制作：", "监制："]):
            problems.append(f"{spec_path.name} 仍有占位或未启用的制作监制署名")
        if node_id == "e3_law" and state["ending"] == "⑧" and "欺骗组织，纪律必究；侵犯信息，依法担责。" not in joined:
            problems.append(f"{spec_path.name} 结局⑧法条旁白未区分纪律与法律责任")

        if node_id == "e2_05":
            expected = "就一杯……应该没事吧？" if state["drink"] == 1 else "就喝了几杯……应该没事吧？"
            other = "就喝了几杯……应该没事吧？" if state["drink"] == 1 else "就一杯……应该没事吧？"
            if expected not in texts or other in texts:
                problems.append(f"{spec_path.name} 酒后内心变体错误")
        if node_id == "e2_06D":
            expected = "公安机关通报了你饮酒驾驶" if state["drive"] else "公司在做业务专项核查"
            other = "公司在做业务专项核查" if state["drive"] else "公安机关通报了你饮酒驾驶"
            if expected not in joined or other in joined:
                problems.append(f"{spec_path.name} 纪检谈话变体错误")
        if node_id == "e2_06Q":
            expected = "那天晚上的事" if state["drive"] else "那盒茶叶" if state["tea"] else "我……没做什么呀？"
            allowed = [expected]
            for candidate in ["那天晚上的事", "那盒茶叶", "我……没做什么呀？"]:
                if (candidate in joined) != (candidate in allowed):
                    problems.append(f"{spec_path.name} 纪检来电内心变体错误：{candidate}")

        for shot_list in SHOTS.values():
            for shot in shot_list:
                if shot.get("node") != node_id and node_id not in (shot.get("also_in") or []):
                    continue
                for caption in conditional_captions(shot, state):
                    if caption not in joined:
                        problems.append(f"{spec_path.name} 缺少路径字幕：{caption}")

    variants = defaultdict(list)
    for rel, (node_id, state) in used.items():
        if "__" not in rel or node_id != "e3_law":
            continue
        spec = SPECS[rel][1]
        signature = json.dumps(spec["clips"], ensure_ascii=False, sort_keys=True)
        variants[signature].append(rel)
    for signature, files in variants.items():
        if len(files) > 1:
            problems.append(f"法条卡变体内容相同：{files}")

    variant_groups = defaultdict(lambda: defaultdict(list))
    for rel in used:
        if "__" not in rel:
            continue
        base = rel.split("__")[0]
        spec = SPECS[rel][1]
        signature = json.dumps(spec["clips"], ensure_ascii=False, sort_keys=True)
        variant_groups[base][signature].append(rel)
    for base, signatures in variant_groups.items():
        if base not in {"final/ep3_e3_1a", "final/ep3_e3_2"}:
            continue
        for files in signatures.values():
            if len(files) > 1:
                problems.append(f"应有差异的变体时间线相同：{files}")

    print(f"共 {path_count} 条路径、{len(used)} 条正式路径视频")
    print("已检查：条件台词唯一性、第二集关键内容、第三集路径字幕、字幕时间、占位引用、废止内容及变体差异")
    if problems:
        print("发现问题：")
        for problem in sorted(set(problems)):
            print(" -", problem)
        raise SystemExit(1)
    print("全部通过")


if __name__ == "__main__":
    main()
