#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把两条代表性互动路线导出为带选择提示卡的线性送审视频。"""

import json
import re
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
FINAL = OUT / "final"
REVIEW = OUT / "review"
TMP = OUT / "_post_tmp" / "review_export"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
FONT = "C:/Windows/Fonts/msyh.ttc"
FONT_B = "C:/Windows/Fonts/msyhbd.ttc"
CARD_SECONDS = 3

ROUTES = [
    {
        "slug": "clean",
        "title": "清白线送审版",
        "ending": "结局① 坚守的收获",
        "score": 100,
        "items": [
            ("title", "《选择》\n清白线送审版\nAI 合成 · 人物及情节均为虚构\n含互动选择提示卡"),
            ("video", "ep1_full.mp4"),
            ("video", "ep2_e2_00.mp4"),
            ("video", "ep2_e2_01.mp4"),
            ("choice", "选择①\n你的选择：婉言谢绝\n合规分 +5"),
            ("video", "ep2_e2_01b.mp4"),
            ("video", "ep2_e2_02.mp4"),
            ("choice", "选择②\n你的选择：拒绝提供客户资料\n合规分 +15"),
            ("video", "ep2_e2_02b.mp4"),
            ("video", "ep2_e2_03.mp4"),
            ("choice", "选择③\n你的选择：挂断电话，向公司报告\n合规分 +15"),
            ("video", "ep2_e2_03Qa.mp4"),
            ("video", "ep2_e2_04.mp4"),
            ("choice", "选择④\n你的选择：以茶代酒\n合规分 +5"),
            ("video", "ep2_e2_04a.mp4"),
            ("video", "ep2_e2_06Q__tea0_drive0.mp4"),
            ("video", "ep3_e3_00.mp4"),
            ("video", "ep3_e3_1a__report1_tea0.mp4"),
            ("video", "ep3_e3_1c.mp4"),
            ("video", "ep3_e3_law__1.mp4"),
            ("video", "ep3_e3_ask.mp4"),
            ("video", "ep3_e3_end.mp4"),
        ],
    },
    {
        "slug": "drunk",
        "title": "醉驾线送审版",
        "ending": "结局⑨ 醉驾入刑",
        "score": 0,
        "items": [
            ("title", "《选择》\n醉驾线送审版\nAI 合成 · 人物及情节均为虚构\n含互动选择提示卡"),
            ("video", "ep1_full.mp4"),
            ("video", "ep2_e2_00.mp4"),
            ("video", "ep2_e2_01.mp4"),
            ("choice", "选择①\n你的选择：收下茶叶\n合规分 −10"),
            ("video", "ep2_e2_01a.mp4"),
            ("video", "ep2_e2_02.mp4"),
            ("choice", "选择②\n你的选择：按要求发送客户资料\n合规分 −30"),
            ("video", "ep2_e2_02a.mp4"),
            ("video", "ep2_e2_03.mp4"),
            ("video", "ep2_e2_03D.mp4"),
            ("video", "ep2_e2_04.mp4"),
            ("choice", "选择④\n你的选择：一杯接一杯地喝\n合规分 −20"),
            ("video", "ep2_e2_04c.mp4"),
            ("video", "ep2_e2_05__drink2.mp4"),
            ("choice", "选择⑤\n你的选择：自己开车回去\n合规分 −30"),
            ("video", "ep2_e2_05c.mp4"),
            ("video", "ep3_e3_00.mp4"),
            ("video", "ep3_e3_9__lineD.mp4"),
            ("video", "ep3_e3_law__9.mp4"),
            ("video", "ep3_e3_ask.mp4"),
            ("video", "ep3_e3_end.mp4"),
        ],
    },
]


def run(args):
    result = subprocess.run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error"] + args,
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode:
        raise RuntimeError(result.stderr[-1500:])


def make_card(path, text):
    img = Image.new("RGB", (1344, 768), (6, 10, 18))
    draw = ImageDraw.Draw(img)
    draw.rectangle((0, 0, 1344, 8), fill=(232, 181, 74))
    lines = text.split("\n")
    fonts = [ImageFont.truetype(FONT_B, 54)] + [ImageFont.truetype(FONT, 42)] * (len(lines) - 1)
    heights = [76] + [62] * (len(lines) - 1)
    y = (768 - sum(heights) - 18 * (len(lines) - 1)) // 2
    colors = [(232, 181, 74)] + [(232, 232, 232)] * (len(lines) - 1)
    for line, font, height, color in zip(lines, fonts, heights, colors):
        box = draw.textbbox((0, 0), line, font=font)
        draw.text(((1344 - (box[2] - box[0])) // 2, y), line, font=font, fill=color)
        y += height + 18
    img.save(path)


def media_seconds(path):
    result = subprocess.run([FFMPEG, "-hide_banner", "-i", str(path)], capture_output=True,
                            text=True, encoding="utf-8", errors="replace")
    match = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", result.stderr)
    if not match:
        raise RuntimeError(f"无法读取时长：{path}")
    return int(match[1]) * 3600 + int(match[2]) * 60 + float(match[3])


def export_route(route):
    card_index = 0
    concat = []
    for kind, value in route["items"]:
        if kind == "video":
            source = FINAL / value
            if not source.exists():
                raise FileNotFoundError(source)
            concat.append(source)
            continue
        card_index += 1
        stem = f"{route['slug']}_card_{card_index:02d}"
        png = TMP / f"{stem}.png"
        mp4 = TMP / f"{stem}.mp4"
        value = "\n".join(line for line in value.splitlines() if not line.startswith("合规分"))
        make_card(png, value)
        run(["-loop", "1", "-i", str(png), "-f", "lavfi", "-i",
             "anullsrc=channel_layout=stereo:sample_rate=48000", "-t", str(CARD_SECONDS),
             "-r", "24", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-ar", "48000", "-ac", "2", "-shortest", str(mp4)])
        concat.append(mp4)
    list_file = TMP / f"{route['slug']}_concat.txt"
    list_file.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in concat), encoding="utf-8")
    dest = REVIEW / f"选择-{route['title']}.mp4"
    run(["-f", "concat", "-safe", "0", "-i", str(list_file), "-c", "copy",
         "-movflags", "+faststart", str(dest)])
    run(["-v", "error", "-i", str(dest), "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-"])
    return dest, media_seconds(dest)


def main():
    subprocess.run([sys.executable, str(ROOT / "scripts" / "content_check.py")], cwd=ROOT, check=True)
    REVIEW.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    results = []
    for route in ROUTES:
        dest, seconds = export_route(route)
        results.append((route, dest, seconds))
        print(f"{dest.name}: {seconds:.1f}s, {dest.stat().st_size / 1048576:.1f} MiB")
    lines = [
        "# 《选择》送审材料说明", "",
        "本次提供两条代表性路线的线性送审视频。视频由当前正式互动节点串联，在每个互动位置插入 3 秒选择提示卡，未新增或改写剧情。", "",
        "| 视频 | 路线 | 结局 | 含提示卡时长 |",
        "|---|---|---|---:|",
    ]
    for route, dest, seconds in results:
        lines.append(f"| `{dest.name}` | {route['title']} | {route['ending']} | {int(seconds // 60)}:{int(seconds % 60):02d} |")
    lines += ["", "互动 Web 正式版共 64 条观看路径、9 种结局；本送审包不逐条展开全部路径。", ""]
    (REVIEW / "送审材料说明.md").write_text("\n".join(lines), encoding="utf-8")
    (REVIEW / "review_manifest.json").write_text(json.dumps([
        {"file": dest.name, "route": route["slug"], "ending": route["ending"],
         "score": route["score"], "seconds": seconds} for route, dest, seconds in results
    ], ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
