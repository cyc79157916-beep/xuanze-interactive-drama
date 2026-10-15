#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
按剧情节点出后期时间线：story.json 的每个节点一个时间线，素材不齐也能出占位成片

  python build_nodes.py --episode 2 --placeholder              # 全量
  python build_nodes.py --episode 3 --placeholder --nodes e3_2,e3_law

- 镜头按 node 字段分组，每个节点生成 shots/post_ep{N}_node_<节点>.json，成片 final/ep{N}_<节点>.mp4
- 镜头构建复用 build_timeline.build_spec（占位画面、卡片、台词配音都在里面）；BGM 每节点统一 DEFAULT_BGM
- by_ending 镜头（ep3_law-1 法条卡）按 story.json 的 9 个结局展开成变体：
  画面 output/<镜头id>__<n>.mp4，时间线 post_ep{N}_node_<节点>__<n>.json（n=1..9，对应结局①…⑨）
"""

import argparse
import json
import sys
from pathlib import Path

import build_timeline as bt

sys.stdout.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent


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
    endings = list((story.get("endings") or {}).keys())            # ①…⑨
    titles = {k: v.get("title", "") for k, v in story["nodes"].items()}

    # 按 node 分组（保持分镜顺序）；c1…c7 这类选择节点没有镜头，自然不出现
    groups = {}
    for s in shots:
        groups.setdefault(s.get("node"), []).append(s)
    want = set(args.nodes.split(",")) if args.nodes else None

    built, total_billed, total_ph = 0, 0, 0
    for node, node_shots in groups.items():
        if not node or (want and node not in want):
            continue
        multi = any(s.get("by_ending") for s in node_shots)
        variants = range(1, len(endings) + 1) if multi else [None]
        for v in variants:
            suffix = f"__{v}" if v else ""
            expanded = []
            for s in node_shots:
                be = s.get("by_ending")
                if not be:
                    expanded.append(s)
                    continue
                e = be[endings[v - 1]]                   # 法条卡变体：条文上屏（law 样式），旁白走 TTS
                expanded.append({**{k: val for k, val in s.items() if k != "by_ending"},
                                 "id": f"{s['id']}{suffix}",
                                 "lines": [{"who": "旁白", "text": e["narration"]}],
                                 "card_law": e["law"]})
            clips, segs, billed, skipped, n_ph = bt.build_spec(shots, ov, expanded, placeholder=args.placeholder)
            if not clips:
                print(f"[{node}{suffix}] 没有可用镜头，跳过：" + "；".join(skipped))
                continue
            # 节点级 BGM：结局①④⑤用释然，法条卡用庄严，其余默认紧张（10/15 真配乐入库后定）
            node_bgm = {"e3_1a": "bgm_relief", "e3_1c": "bgm_relief", "e3_4": "bgm_relief", "e3_5": "bgm_relief",
                        "e3_law": "bgm_solemn"}
            bgm = [dict(b, file=f"audio/sfx/{node_bgm[node]}.wav") for b in bt.DEFAULT_BGM] \
                if node in node_bgm else bt.DEFAULT_BGM
            spec = {
                "out": f"final/ep{args.episode}_{node}{suffix}.mp4",
                "default_look": "neutral",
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
