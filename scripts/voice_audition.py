#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配音试听：给每个角色合成 3 个候选音色，读该角色的一句真实台词，
并生成一个可以直接点播放的网页 output/audio/audition/index.html（音频内嵌，不依赖其他文件）。
已合成过的不会重复计费。
"""

import base64
import html
import json
import sys
from pathlib import Path

import h3_client as h3
import tts_client

sys.stdout.reconfigure(encoding="utf-8")

V = "Chinese (Mandarin)_"
# (角色, 说明, 试读台词, [(voice_id, speed, pitch), ...])
ROLES = [
    ("片区经理", "45岁，严肃", "晓婷，你目前18个宽带，进度偏慢。",
     [(V + "Reliable_Executive", 1.0, 0), ("male-qn-badao", 1.0, -1), (V + "Male_Announcer", 1.0, 0)]),
    ("张晓婷", "28岁，温和疲惫", "还差42个宽带，28个套餐……房贷怎么办？",
     [(V + "Gentle_Senior", 0.95, 0), (V + "Warm_Bestie", 0.95, 0), (V + "Sweet_Lady", 0.92, 0)]),
    ("李娜", "30岁，精明", "晓婷，你太老实了。光靠正常跑客户，哪来得及？",
     [("female-yujie", 1.0, 0), (V + "Mature_Woman", 1.0, 0), ("female-tianmei", 1.05, 0)]),
    ("老公", "30岁，疲惫", "这个月房贷你交了吗？我被投诉，扣了2000块……",
     [(V + "Southern_Young_Man", 0.98, 0), (V + "Gentle_Youth", 0.95, -1), ("male-qn-qingse", 0.95, 0)]),
    ("婆婆", "65岁，慈祥", "晓婷啊，我的降压药快吃完了，记得带发票报销。",
     [(V + "Kind-hearted_Elder", 0.9, 0), (V + "Kind-hearted_Antie", 0.88, -2), ("female-chengshu", 0.88, -3)]),
    ("王姐", "50岁，爽朗热情", "小张啊！你每次来都帮我解决问题，真贴心！",
     [(V + "Kind-hearted_Antie", 1.05, 0), (V + "Wise_Women", 1.05, 1), ("female-chengshu", 1.05, 1)]),
    ("小王", "35岁，油滑", "晓婷姐，听说你这个月业绩有点紧张？",
     [(V + "Unrestrained_Young_Man", 1.05, 0), ("male-qn-jingying", 1.05, 0), (V + "Stubborn_Friend", 1.05, 0)]),
    ("刘阿姨", "62岁，和善热情", "小张，你真是太热心了！每次有问题你都来！",
     [(V + "Wise_Women", 1.0, -1), (V + "Kind-hearted_Antie", 0.95, -2), ("female-chengshu", 0.95, -2)]),
    ("纪检组长", "50岁，沉稳严肃", "张晓婷同志，请你如实说明一下情况。",
     [(V + "Male_Announcer", 0.92, -1), (V + "Reliable_Executive", 0.92, -3), (V + "Sincere_Adult", 0.92, -2)]),
    ("纪检组员", "32岁，干练", "这三个客户电话打不通，地址也是假的。",
     [(V + "Sincere_Adult", 1.0, 0), (V + "Gentleman", 1.0, 0), (V + "Lyrical_Voice", 1.0, 0)]),
    ("民警（女）", "33岁，严肃干练", "张晓婷，你涉嫌侵犯公民个人信息罪，请配合调查。",
     [(V + "News_Anchor", 1.0, 0), ("female-yujie", 0.98, -2), (V + "Mature_Woman", 0.95, -2)]),
    ("法官", "52岁，庄重", "被告人张晓婷，判处有期徒刑六个月，缓刑一年。",
     [("female-chengshu", 0.9, 0), (V + "News_Anchor", 0.88, -2), (V + "Wise_Women", 0.9, -1)]),
    ("交警", "30岁，警觉", "请配合吹气检测。请下车。",
     [("male-qn-badao", 1.0, 0), ("male-qn-jingying", 1.0, 0), (V + "Southern_Young_Man", 1.0, 0)]),
    ("旁白", "沉稳", "陷阱，就这样一点点张开。",
     [(V + "Radio_Host", 0.9, 0), (V + "Male_Announcer", 0.9, 0), (V + "Lyrical_Voice", 0.9, 0)]),
]

OUT = h3.OUTPUT_DIR / "audio" / "audition"


def main():
    names = {v["voice_id"]: v["voice_name"] for v in tts_client.list_voices().get("system_voice", [])}
    OUT.mkdir(parents=True, exist_ok=True)
    cards, chars, made = [], 0, 0
    for i, (role, desc, line, cands) in enumerate(ROLES, 1):
        players = []
        for k, (vid, speed, pitch) in enumerate(cands):
            path = OUT / f"{i:02d}_{k + 1}.mp3"
            if not path.exists():
                tts_client.synthesize(line, vid, path, speed=speed, pitch=pitch)
                chars += len(line)
                made += 1
            b64 = base64.b64encode(path.read_bytes()).decode()
            label = names.get(vid, vid)
            players.append(
                f'<div class="p"><div class="t"><b>{"ABC"[k]}</b> {html.escape(label)}'
                f'<span>语速{speed}{"" if not pitch else " 音调%+d" % pitch}</span></div>'
                f'<audio controls preload="none" src="data:audio/mpeg;base64,{b64}"></audio></div>')
        cards.append(f'<section><h2>{i}. {html.escape(role)}<small>{html.escape(desc)}</small></h2>'
                     f'<p class="line">“{html.escape(line)}”</p>{"".join(players)}</section>')

    page = f"""<!doctype html><html lang="zh"><meta charset="utf-8"><title>配音音色试听</title>
<style>
body{{font:15px/1.5 "Microsoft YaHei",sans-serif;background:#f4f5f7;margin:0;padding:24px;color:#222}}
h1{{margin:0 0 4px}} .tip{{color:#666;margin-bottom:18px}}
section{{background:#fff;border-radius:10px;padding:14px 18px;margin:0 0 14px;box-shadow:0 1px 3px #0001}}
h2{{margin:0 0 4px;font-size:18px}} h2 small{{font-weight:400;color:#888;margin-left:10px;font-size:13px}}
.line{{margin:2px 0 10px;color:#444}}
.p{{display:flex;align-items:center;gap:14px;padding:4px 0;border-top:1px dashed #eee}}
.t{{width:330px}} .t b{{display:inline-block;width:22px;height:22px;line-height:22px;text-align:center;border-radius:50%;background:#2f5da8;color:#fff;margin-right:8px}}
.t span{{color:#999;margin-left:8px;font-size:12px}} audio{{height:34px}}
</style><h1>配音音色试听</h1>
<div class="tip">每个角色 3 个候选（A/B/C），读的是剧本里的真实台词。听完告诉我每个角色选哪一个，例如“李娜选B”。同性别的角色请尽量听出区别。</div>
{"".join(cards)}</html>"""
    (OUT / "index.html").write_text(page, encoding="utf-8")
    print(f"新合成 {made} 条，计费 {chars} 个字符；网页 {OUT / 'index.html'}（{(OUT / 'index.html').stat().st_size // 1024} KB）")


if __name__ == "__main__":
    main()
