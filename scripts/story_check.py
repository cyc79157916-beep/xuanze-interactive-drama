#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
剧情图检查：把 shots/story.json 里所有观看路径穷举一遍，核对
  - 每条路径都走到结局，没有死路
  - 第二、三集每集 ≤ 3 分钟；第一集约 3:16 已确认，按 200 秒上限验收（选择停顿不计）
  - 9 个结局都能走到，没有永远到不了的节点
  - 全程守住底线的路径合规分正好满分

条件写法（播放页用同一套规则）：{"line": "D", "drink": 1} 表示各项都相等才算满足；
next / to 可以是节点名，也可以是 [{"when": 条件, "to": 节点}, ..., {"to": 默认节点}]。

  python story_check.py           打印汇总
  python story_check.py --paths   连每条路径的选择也打印出来
  python story_check.py --sync    先按 --shots 的算法，把节点时长写回 story.json（只改 "sec" 数字，其余格式不动）
  python story_check.py --shots   节点时长改用 shots/episode{N}.json 里已写好的分镜（镜头 duration 之和，
                                  每镜再加 0.3 秒实际渲染余量）；还没写分镜的节点沿用 story.json 里的预算，
                                  并打印每个节点"预算 vs 分镜"的差异
"""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
STORY = json.loads((HERE / "shots" / "story.json").read_text(encoding="utf-8"))
NODES = STORY["nodes"]
EP_LIMITS = {1: 200, 2: 180, 3: 180}


def apply_actual_videos():
    path = HERE.parent / "output" / "final" / "ep1_full.mp4"
    if not path.exists():
        return {}
    import cv2
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS)
    frames = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    cap.release()
    if fps <= 0 or frames <= 0:
        raise SystemExit(f"无法读取实际成片时长：{path}")
    seconds = frames / fps
    NODES["e1"]["sec"] = round(seconds)
    return {"e1": seconds}


def matches(when, state):
    return all(state.get(k) == v for k, v in (when or {}).items())


def resolve(target, state):
    """节点名或条件列表 → 节点名"""
    if not isinstance(target, list):
        return target
    for rule in target:
        if matches(rule.get("when"), state):
            return rule["to"]
    raise ValueError(f"条件列表没有命中任何分支：{target}，状态 {state}")


def walk(node_id, state, score, secs, choices, seen, out):
    while node_id is not None:
        seen.add(node_id)
        node = NODES[node_id]
        kind = node.get("type", "video")
        if kind == "choice":
            for opt in node["options"]:
                s = {**state, **opt.get("set", {})}
                next_score = max(STORY["score"]["min"], min(STORY["score"]["max"], score + opt["score"]))
                walk(resolve(opt["to"], s), s, next_score, dict(secs),
                     choices + [f"{node['no']}{opt['label']}"], seen, out)
            return
        if kind == "video":
            secs[node["ep"]] = secs.get(node["ep"], 0) + node["sec"]
            if "ending" in node:
                state = {**state, "ending": node["ending"]}
        node_id = resolve(node["next"], state)
    lo, hi = STORY["score"]["min"], STORY["score"]["max"]
    out.append(dict(ending=state["ending"], secs=secs, score=max(lo, min(hi, score)), raw=score, choices=choices))


SHOT_OVERHEAD = 0.3     # H3 的 5 秒镜头实际 5.17 秒，6 秒镜头实际 6.59 秒，平均多约 0.3 秒


def apply_shots():
    """用分镜 JSON 里的镜头时长覆盖节点预算。镜头的 node 是它所在节点；also_in 里列出的节点共用这个镜头"""
    per, count = defaultdict(float), defaultdict(int)
    for f in sorted((HERE / "shots").glob("episode[0-9].json")):
        override_path = HERE / "shots" / f"post_overrides_ep{f.stem[-1]}.json"
        overrides = json.loads(override_path.read_text(encoding="utf-8")).get("shots", {}) if override_path.exists() else {}
        for sh in json.loads(f.read_text(encoding="utf-8")):
            duration = sh.get("duration", 5)
            cut = overrides.get(sh["id"], {}).get("cut")
            if cut:
                duration = min(duration, cut)
            if not sh.get("duration_includes_hold"):
                duration += sh.get("hold", 0)
            for n in [sh.get("node")] + list(sh.get("also_in") or []):
                if n:
                    per[n] += duration + SHOT_OVERHEAD
                    count[n] += 1
    rows = []
    for n, sec in per.items():
        if n not in NODES:
            raise SystemExit(f"分镜里的节点 {n} 不在 story.json 里")
        rows.append((n, NODES[n]["sec"], round(sec, 1), count[n]))
        NODES[n]["sec"] = round(sec)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paths", action="store_true")
    ap.add_argument("--shots", action="store_true")
    ap.add_argument("--sync", action="store_true")
    args = ap.parse_args()
    if args.sync:
        import re
        rows = apply_shots()
        path = HERE / "shots" / "story.json"
        text = path.read_text(encoding="utf-8")
        for n, _, real, _ in rows:
            text, k = re.subn(rf'("{re.escape(n)}":\s*\{{"ep": \d, "sec": )\d+', rf"\g<1>{round(real)}", text)
            assert k == 1, f"story.json 里找不到节点 {n} 的 sec"
        path.write_text(text, encoding="utf-8")
        print(f"已把 {len(rows)} 个节点的时长写回 story.json")
        sys.exit(0)
    if args.shots:
        print(f"{'节点':<10}{'预算':>5}{'分镜':>7}{'镜数':>5}")
        for n, budget, real, cnt in apply_shots():
            flag = "  ← 超预算" if real > budget + 1 else ""
            print(f"{n:<10}{budget:>4}s{real:>6.1f}s{cnt:>5}{flag}")
        print()

    actual = apply_actual_videos()
    for node_id, seconds in actual.items():
        print(f"{node_id} 实际成片：{seconds:.3f} 秒；已确认验收上限：{EP_LIMITS[NODES[node_id]['ep']]} 秒")

    paths, seen = [], set()
    walk(STORY["start"], dict(STORY["state"]), STORY["score"]["start"], {}, [], seen, paths)

    problems = []
    for p in paths:
        if p["ending"] not in STORY["endings"]:
            problems.append(f"没有走到结局：{' → '.join(p['choices'])}")
        for ep, sec in p["secs"].items():
            if sec > EP_LIMITS[ep]:
                problems.append(f"第{ep}集 {sec} 秒超时：{' → '.join(p['choices'])}")
    missing = [e for e in STORY["endings"] if e not in {p["ending"] for p in paths}]
    if missing:
        problems.append(f"走不到的结局：{missing}")
    unreachable = sorted(set(NODES) - seen)
    if unreachable:
        problems.append(f"走不到的节点：{unreachable}")
    best = max(paths, key=lambda p: p["raw"])
    if best["raw"] != STORY["score"]["max"]:
        problems.append(f"最高分路径是 {best['raw']} 分，不是满分：{' → '.join(best['choices'])}")

    by_end = defaultdict(list)
    for p in paths:
        by_end[p["ending"]].append(p)
    print(f"共 {len(paths)} 条观看路径，{len(NODES)} 个节点\n")
    print(f"{'结局':<14}{'路径数':>5}{'第二集最长':>9}{'第三集最长':>9}{'合规分':>10}{'选择次数':>8}")
    for e, title in STORY["endings"].items():
        ps = by_end.get(e, [])
        if not ps:
            continue
        ep2 = max(p["secs"].get(2, 0) for p in ps)
        ep3 = max(p["secs"].get(3, 0) for p in ps)
        sc = sorted(p["score"] for p in ps)
        nc = sorted(len(p["choices"]) for p in ps)
        print(f"{e}{title:<12}{len(ps):>5}{ep2:>8}s{ep3:>8}s{sc[0]:>6}–{sc[-1]:<3}{nc[0]:>5}–{nc[-1]}")
    longest = max(paths, key=lambda p: p["secs"].get(2, 0))
    print(f"\n第二集最长：{longest['secs'][2]} 秒  {' → '.join(longest['choices'][:5])}")
    print(f"满分路径：{best['raw']} 分  {' → '.join(best['choices'])}")

    if args.paths:
        print()
        for p in sorted(paths, key=lambda p: p["ending"]):
            print(f"{p['ending']} {p['score']:>3}分 二{p['secs'].get(2, 0):>4}s 三{p['secs'].get(3, 0):>4}s  {' → '.join(p['choices'])}")

    print("\n" + ("全部通过" if not problems else "发现问题：\n  " + "\n  ".join(problems)))
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
