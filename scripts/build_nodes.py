#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
按剧情节点出后期时间线：story.json 的每个节点一个时间线，素材不齐也能出占位成片

  python build_nodes.py --episode 2 --placeholder              # 全量
  python build_nodes.py --episode 3 --placeholder --nodes e3_2,e3_law

- 镜头按 node 分组，also_in 共用镜头按 slot 插回目标节点
- story.json 的 variants 展开为独立时间线，lines/caption/card_lines 的 when 只保留当前路径命中的内容
- 文件名为 post_ep{N}_node_<节点>__<条件>.json 和 final/ep{N}_<节点>__<条件>.mp4；法条卡按 9 个结局展开
- 镜头构建复用 build_timeline.build_spec（占位画面、卡片、台词配音都在里面）；BGM 每节点统一 DEFAULT_BGM
"""

import argparse
import json
import sys
from pathlib import Path

import build_timeline as bt

sys.stdout.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent


def matches(when, state):
    return not when or all(state.get(k) == v for k, v in when.items())


def conditional(value, state):
    if isinstance(value, list):
        return [conditional(v, state) for v in value if matches(v.get("when") if isinstance(v, dict) else None, state)]
    if isinstance(value, dict):
        return {k: conditional(v, state) for k, v in value.items() if k != "when"}
    return value


def ordered_shots(shots, node):
    own = [s for s in shots if s.get("node") == node]
    combined = own + [s for s in shots if node in (s.get("also_in") or [])]
    own_index = {id(s): i for i, s in enumerate(own)}
    indexed = {id(s): i for i, s in enumerate(shots)}

    def position(s):
        slot = (s.get("slot") or {}).get(node)
        return slot * 2 - 1 if slot is not None else own_index.get(id(s), 0) * 2

    return sorted(combined, key=lambda s: (position(s), indexed[id(s)]))


def variant_states(node_info, endings):
    if node_info.get("variants") == ["ending"]:
        return [(f"__{i}", {"ending": ending}) for i, ending in enumerate(endings, 1)]
    axes = node_info.get("variants") or []
    values = {"tea": [0, 1], "report": [0, 1], "drink": [1, 2], "drive": [0, 1], "line": ["D", "Q", "S"]}
    states = [{}]
    for axis in axes:
        states = [{**state, axis: value} for state in states for value in values[axis]]
    fixed = {"e3_4": {"drive": 0}, "e3_5": {"drive": 1}}
    result = []
    for state in states:
        state = {**state, **fixed.get(node_info["id"], {}), "ending": node_info.get("ending")}
        suffix = "__" + "_".join(f"{k}{state[k]}" for k in axes) if axes else ""
        result.append((suffix, state))
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", type=int, required=True)
    ap.add_argument("--placeholder", action="store_true", help="视频没生成的镜头用占位画面补齐")
    ap.add_argument("--nodes", help="只建这些节点，逗号分隔，如 e2_01,e3_law")
    args = ap.parse_args()

    story = json.loads((HERE / "shots" / "story.json").read_text(encoding="utf-8"))
    shots = json.loads((HERE / "shots" / f"episode{args.episode}.json").read_text(encoding="utf-8"))
    ov_file = HERE / "shots" / f"post_overrides_ep{args.episode}.json"
    ov = json.loads(ov_file.read_text(encoding="utf-8")) if ov_file.exists() else {}
    endings = list((story.get("endings") or {}).keys())
    titles = {k: v.get("title", "") for k, v in story["nodes"].items()}
    groups = {node: ordered_shots(shots, node) for node in dict.fromkeys(s.get("node") for s in shots if s.get("node"))}
    want = set(args.nodes.split(",")) if args.nodes else None

    built, total_billed, total_ph = 0, 0, 0
    for node, node_shots in groups.items():
        if want and node not in want:
            continue
        node_info = {**story["nodes"][node], "id": node}
        for suffix, state in variant_states(node_info, endings):
            expanded = []
            for s in node_shots:
                be = s.get("by_ending")
                if be:
                    e = be[state["ending"]]
                    s = {**{k: val for k, val in s.items() if k != "by_ending"},
                         "id": f"{s['id']}{suffix}",
                         "lines": [{"who": "旁白", "text": e["narration"]}],
                         "card_law": e["law"]}
                expanded.append({k: conditional(v, state) if k in ("lines", "caption", "card_lines") else v
                                 for k, v in s.items()})
            clips, segs, billed, skipped, n_ph = bt.build_spec(shots, ov, expanded, placeholder=args.placeholder)
            if not clips:
                print(f"[{node}{suffix}] 没有可用镜头，跳过：" + "；".join(skipped))
                continue
            node_bgm = {"e3_1a": "bgm_relief", "e3_1c": "bgm_relief", "e3_4": "bgm_relief", "e3_5": "bgm_relief",
                        "e3_law": "bgm_solemn"}
            bgm = [dict(b, file=f"audio/sfx/{node_bgm[node]}.wav") for b in bt.DEFAULT_BGM] \
                if node in node_bgm else bt.DEFAULT_BGM
            spec = {
                "out": f"final/ep{args.episode}_{node}{suffix}.mp4",
                "default_look": "neutral",
                "variant": state,
                "bgm": bgm,
                "tables": ov.get("tables", {}),
                "clips": clips,
            }
            dst = HERE / "shots" / f"post_ep{args.episode}_node_{node}{suffix}.json"
            dst.write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
            built += 1
            total_billed += billed
            total_ph += n_ph
            print(f"[{node}{suffix}] {titles.get(node, '')}：{len(clips)} 个片段 -> {dst.name}"
                  + (f"（占位 {n_ph}）" if n_ph else ""))
            for s in skipped:
                print("  跳过", s)

    print(f"完成：{built} 条节点时间线；占位画面共 {total_ph} 个；配音新计费 {total_billed} 个字符")


if __name__ == "__main__":
    main()
