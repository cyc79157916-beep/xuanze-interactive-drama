#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
第一集生产入口（数据源：shots/characters.json + shots/episode1.json）

  python run_episode.py env                            环境体检（依赖、ffmpeg、字体）
  python run_episode.py faces [角色名 ...] [--n 2]     生成脸模候选图
  python run_episode.py pick 角色名 序号                选定某张候选图作为该角色的固定脸模
  python run_episode.py prompt 镜头id ...               只打印最终提示词，不调用接口
  python run_episode.py shot 镜头id ... [--force]       提交并等待下载（会扣视频额度）；--force 重拍，上一版存为 <id>_take<N>.mp4
                                                       镜头id 写 ep1_1-04 或 1-04 均可
  python run_episode.py status                          查看所有已提交任务
  python run_episode.py voices [--refresh]              查询并缓存可用音色（不计费）
  python run_episode.py say 文本 --voice ID --out 文件   合成一句配音（按字数计费，很便宜）
"""

import argparse
import importlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

import h3_client as h3
import tts_client

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
CHAR_DIR = HERE / "characters"
CHARS = json.loads((HERE / "shots" / "characters.json").read_text(encoding="utf-8"))
# 三集的镜头合并成一张表（镜头号都带 ep1_/ep2_/ep3_ 前缀，不会重名）
SHOTS = {}
for _f in sorted((HERE / "shots").glob("episode[0-9].json")):
    SHOTS.update({s["id"]: s for s in json.loads(_f.read_text(encoding="utf-8"))})
STRICT = True       # prompt 命令只看提示词，场景参考的素材还没拍出来时不报错（STRICT=False）


def shot_id(sid: str) -> str:
    """完整镜头号，或省略前缀：1-04 → ep1_1-04，01-1 → ep2_01-1。前缀省略后有歧义时报错"""
    if sid in SHOTS:
        return sid
    hits = [f"ep{n}_{sid}" for n in (1, 2, 3) if f"ep{n}_{sid}" in SHOTS]
    if len(hits) == 1:
        return hits[0]
    raise SystemExit(f"没有镜头 {sid}" if not hits else f"镜头号 {sid} 有歧义：{hits}，请写完整")


def face_ref(name: str):
    """已选定的脸模：characters/<id>/ref_front.png"""
    p = CHAR_DIR / CHARS["characters"][name]["id"] / "ref_front.png"
    return p if p.exists() else None


def scene_ref(spec: str) -> Path:
    """场景参考图："ep1_1-06.mp4@0.3" → 从已生成的镜头里截这一帧，存到 output/_refs/。
    用来让同一场景的不同镜头保持同一张桌子、同样的座次和陈设"""
    video, _, sec = spec.partition("@")
    out = h3.OUTPUT_DIR / "_refs" / f"{Path(video).stem}_{sec}.jpg"
    if out.exists():
        return out
    if not STRICT and not (h3.OUTPUT_DIR / video).exists():
        return out                                   # 只看提示词：参考镜头还没拍
    import cv2
    cwd = os.getcwd()
    os.chdir(h3.OUTPUT_DIR)                      # OpenCV 打不开中文路径
    try:
        cap = cv2.VideoCapture(video)
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(float(sec) * cap.get(cv2.CAP_PROP_FPS)))
        ok, frame = cap.read()
        cap.release()
    finally:
        os.chdir(cwd)
    if not ok:
        raise SystemExit(f"场景参考图截不出来：output/{spec}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 92])[1].tobytes())
    return out


def pad_audio(src: Path, seconds: float) -> Path:
    """在音频末尾补静音到指定时长，存为同名 _pad.wav（WAV 也是 H3 接受的参考音频格式）"""
    dst = src.with_name(f"{src.stem}_pad.wav")
    if not dst.exists():
        import imageio_ffmpeg
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-hide_banner", "-loglevel", "error", "-i", str(src),
                        "-af", f"apad=whole_dur={seconds}", "-ar", "32000", "-ac", "1", str(dst)], check=True)
    return dst


# 音画同出时写进提示词的语气（台词里没写 tone 时按 emotion 取）
TONE = {"angry": "严厉、愤怒", "sad": "低落、疲惫", "fearful": "犹豫、不安，声音发虚", "happy": "轻松、带着笑意",
        "calm": "平静", "surprised": "吃惊", "disgusted": "厌烦"}


def build_prompt(shot: dict):
    """返回 (提示词, 参考图列表, 参考音频列表)。参考图顺序即提示词里的 图片1、图片2…，参考音频即 音频1、音频2…

    shot["native_audio"] 为真时走"音画同出"：画面里的台词和画外台词写进提示词，让 H3 生成人声、嘴型，
    并让人物动作跟着声音走（例如听到"散会"才起身）；内心独白仍后期配音。
    每个说话人附一段本句的 TTS 配音作为音色参考（2–15 秒）"""
    refs, intro = [], []
    for name in shot["characters"]:
        p = face_ref(name)
        if p is None:
            raise SystemExit(f"角色「{name}」还没有选定脸模，先运行 faces / pick")
        refs.append(p)
        wear = (shot.get("wardrobe") or {}).get(name)      # 换装（夜里穿睡衣等）：面孔照参考图，衣服按这里
        intro.append(f"图片{len(refs)}中的人物是{name}（{CHARS['characters'][name]['desc']}"
                     + (f"；这场戏里换成了{wear}，不穿参考图里的衣服" if wear else "") + "）")
    parts = []
    if intro:
        parts.append("；".join(intro) + "，画面中必须保持这些人物的面孔与参考图一致。")
    scene, lock, outfit, light = [], False, True, True
    for r in shot.get("scene_refs") or []:
        refs.append(scene_ref(r["from"]))
        scene.append(f"图片{len(refs)}是{r['desc']}")
        lock |= bool(r.get("lock_positions"))
        outfit &= r.get("outfit", True)
        light &= r.get("light", True)            # 白天的参考帧拿来拍夜戏时写 "light": false，不借灯光
    if scene:
        # 默认只借环境和穿着，不借人物的位置和姿势：段 4 第一版参考帧里小王扶着隔板站着，
        # 结果后面每一镜都照搬了这个姿势和构图。只有排座次时（1-01）才加 lock_positions。
        # 换了衣服的戏（夜里穿睡衣）在参考里写 "outfit": false，不借穿着
        if lock:
            tail = "以及每个人所在的位置和穿着，都必须与这些参考画面一致。"
        else:
            tail = (("以及人物的穿着，" if outfit else "") + "都必须与这些参考画面一致；"
                    + ("人物穿着按下面的描述，不照搬参考画面；" if not outfit else "")
                    + "人物的位置、姿势、动作和镜头的景别角度按下面的描述来，不要照搬参考画面。")
        parts.append("；".join(scene) + "。这些是同一个地方在同一场戏里的其他画面：家具、摆设、桌上物品、墙面"
                     + ("和灯光，" if light else "，") + tail
                     + ("" if light else "光线和时间按下面的描述，不照搬参考画面的灯光。"))
    parts += [CHARS["style"] + "。", shot["scene"] + "。", "镜头：" + shot["camera"] + "。"]

    audios = []
    if shot.get("native_audio"):
        voice_of, said = {}, []
        for line in shot.get("lines") or []:
            off = line.get("kind") == "画外"
            if line.get("kind") == "内心" or line.get("dub") == "post" or (not off and line["who"] not in shot["characters"]):
                continue        # 内心独白、旁白、标了 "dub": "post" 的变体台词都后期配音
            who = line["who"]
            if who not in voice_of:
                path, sec, _ = tts_client.speak_cached(line["text"], who, line.get("emotion"))
                if sec < 2:
                    path = pad_audio(path, 2.3)      # H3 要求参考音频 ≥ 2 秒，短台词（如"我办事，你放心！"）后面补静音
                elif sec > 15:
                    raise SystemExit(f"{shot['id']} {who} 的参考音频 {sec:.2f}s，超过 15 秒")
                audios.append(path)
                voice_of[who] = len(audios)
            tone = line.get("tone") or TONE.get(line.get("emotion"), "自然")
            speak = (f"画外传来{who}的声音（画面里看不到{who}），用中文普通话说" if off
                     else f"{who}用中文普通话开口说")
            said.append(f"{speak}（语气{tone}，音色与音频{voice_of[who]}一致）：“{line['text'].rstrip('。')}”")
        if said:
            parts.append("对白：镜头开始约半秒后，" + "；然后".join(said) + "。说话人的嘴型与台词同步，没有说话的人闭着嘴。")
        # native_sfx：动作声音（开门、车门、钥匙……）也交给 H3，和动作同步；后期不再叠加占位音效
        sounds = (["上面的人物对白"] if said else []) + (
            [p.partition("@")[0] for p in re.split("[、，]", shot.get("audio") or "") if p and "背景乐" not in p]
            if shot.get("native_sfx") else [])
        parts.append("声音：只有" + "、".join(sounds + ["轻微的环境声"]) + "，没有背景音乐，没有旁白，"
                     + ("也没有其他人说话。" if said else "没有人说话。"))
    if not shot.get("allow_text"):
        parts.append(CHARS["negative"] + "。")
    return "".join(parts), refs, audios


def cmd_faces(args):
    names = args.names or list(CHARS["characters"])
    for name in names:
        c = CHARS["characters"][name]
        d = CHAR_DIR / c["id"]
        prompt = f"{c['desc']}，{CHARS['portrait_suffix']}"
        print(f"[{name}] 生成 {args.n} 张候选 ...", flush=True)
        for p in h3.generate_image(prompt, n=args.n, save_dir=d, stem="cand"):
            print("   ", p.relative_to(HERE))


def cmd_pick(args):
    c = CHARS["characters"][args.name]
    d = CHAR_DIR / c["id"]
    src = d / f"cand_{args.index}.png"
    if not src.exists():
        raise SystemExit(f"{src} 不存在")
    shutil.copyfile(src, d / "ref_front.png")
    print(f"已选定 {args.name} 的脸模：{src.name} -> ref_front.png")


def cmd_prompt(args):
    global STRICT
    STRICT = False
    for sid in map(shot_id, args.ids):
        text, refs, audios = build_prompt(SHOTS[sid])
        print(f"--- {sid}  参考图 {len(refs)} 张  {[r.parent.name for r in refs]}  参考音频 {len(audios)} 段\n{text}\n")


def cmd_shot(args):
    ids = [shot_id(i) for i in args.ids]
    failed = []
    # 已提交过的镜头不重复扣费，除非 --force
    tasks = h3.load_tasks()
    for sid in ids:
        if sid in tasks and tasks[sid].get("status") in ("submitted", "downloaded") and not args.force:
            print(f"[{sid}] 已有任务 {tasks[sid]['task_id']}（{tasks[sid]['status']}），跳过提交；加 --force 才会重新生成")
            continue
        if tasks.get(sid, {}).get("task_id"):
            moved = h3.archive_take(sid)
            print(f"[{sid}] 上一版已归档" + (f" -> {moved.name}" if moved else "（没有视频文件）"))
        shot = SHOTS[sid]
        text, refs, audios = build_prompt(shot)
        try:
            tid = h3.submit_video(sid, text, refs=refs, audios=audios, duration=shot["duration"])
        except RuntimeError as e:
            print(f"[{sid}] {e}", flush=True)
            failed.append(sid)
            continue
        print(f"[{sid}] 已提交 task_id={tid}，参考图 {len(refs)} 张", flush=True)
    # 先下载已经完成的，再逐个等还在跑的；某一镜超时不影响其他镜头（一次交 7 镜时 4-03 排队超过 20 分钟）
    pending = [s for s in ids if s not in failed and h3.load_tasks().get(s, {}).get("status") != "downloaded"]
    pending.sort(key=lambda s: h3.query_task(h3.load_tasks()[s]["task_id"])["status"] not in h3.DONE)
    late = []
    for sid in pending:
        try:
            path = h3.wait_and_download(sid)
            print(f"[{sid}] 完成 -> {path}")
        except TimeoutError as e:
            print(f"[{sid}] {e}", flush=True)
            late.append(sid)
    if late:
        print(f"还在排队的镜头：{late}。稍后重跑同一条 shot 命令（不加 --force）即可继续下载，不会重复扣费")
    if failed:
        raise SystemExit(f"提交失败的镜头：{failed}")


def cmd_status(_):
    for sid, t in h3.load_tasks().items():
        print(f"{sid:<12} {t.get('status'):<11} task_id={t.get('task_id')}  {t.get('video_path', '')}")


def _run(cmd):
    r = subprocess.run(cmd, capture_output=True)
    return (r.stdout + r.stderr).decode("utf-8", "replace")


def cmd_env(_):
    print(f"Python {platform.python_version()}  ({platform.system()} {platform.release()})")
    for m in ("requests", "dotenv", "cv2", "numpy", "PIL", "imageio_ffmpeg"):
        try:
            mod = importlib.import_module(m)
            print(f"  {m:<15} OK  {getattr(mod, '__version__', '')}")
        except Exception:
            print(f"  {m:<15} 缺失")
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as e:
        print("ffmpeg: 取不到 imageio_ffmpeg 自带的可执行文件:", e)
        return
    print(f"ffmpeg: {exe}")
    print("  版本:", _run([exe, "-hide_banner", "-version"]).splitlines()[0])
    enc = _run([exe, "-hide_banner", "-encoders"])
    flt = _run([exe, "-hide_banner", "-filters"])
    mux = _run([exe, "-hide_banner", "-muxers"])
    for label, ok in (
        ("H.264 编码 libx264", " libx264 " in enc), ("AAC 编码", " aac " in enc),
        ("overlay 滤镜", " overlay " in flt), ("amix 混音", " amix " in flt),
        ("adelay 延时", " adelay " in flt), ("loudnorm 响度", " loudnorm " in flt),
        ("subtitles 滤镜(libass)", " subtitles " in flt), ("drawtext 滤镜", " drawtext " in flt),
        ("concat 滤镜", " concat " in flt), ("mp4 封装", " mp4 " in mux),
    ):
        print(f"  {label:<24} {'OK' if ok else '缺失'}")
    fonts = [p for p in ("msyh.ttc", "msyhbd.ttc", "simhei.ttf", "simsun.ttc", "simkai.ttf")
             if (Path("C:/Windows/Fonts") / p).exists()]
    print("中文字体:", fonts or "未找到")
    print("素材目录: output/ ", "存在" if h3.OUTPUT_DIR.exists() else "不存在")


def cmd_voices(args):
    data = tts_client.list_voices("system", refresh=args.refresh)
    voices = data.get("system_voice") or []
    zh = [v for v in voices if "Mandarin" in v["voice_id"] or v["voice_id"].startswith(("male-", "female-", "presenter", "audiobook"))]
    print(f"系统音色共 {len(voices)} 个，其中中文(普通话)相关 {len(zh)} 个；完整列表见 {tts_client.VOICES_FILE}")


def cmd_say(args):
    out = Path(args.out)
    info = tts_client.synthesize(args.text, args.voice, out, speed=args.speed, emotion=args.emotion)
    print(f"已合成 -> {out}  ({out.stat().st_size} 字节)")
    print("extra_info:", json.dumps(info, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("env"); p.set_defaults(f=cmd_env)
    p = sub.add_parser("faces"); p.add_argument("names", nargs="*"); p.add_argument("--n", type=int, default=2); p.set_defaults(f=cmd_faces)
    p = sub.add_parser("pick"); p.add_argument("name"); p.add_argument("index", type=int); p.set_defaults(f=cmd_pick)
    p = sub.add_parser("prompt"); p.add_argument("ids", nargs="+"); p.set_defaults(f=cmd_prompt)
    p = sub.add_parser("shot"); p.add_argument("ids", nargs="+"); p.add_argument("--force", action="store_true"); p.set_defaults(f=cmd_shot)
    p = sub.add_parser("status"); p.set_defaults(f=cmd_status)
    p = sub.add_parser("voices"); p.add_argument("--refresh", action="store_true"); p.set_defaults(f=cmd_voices)
    p = sub.add_parser("say"); p.add_argument("text"); p.add_argument("--voice", required=True)
    p.add_argument("--out", required=True); p.add_argument("--speed", type=float, default=1.0)
    p.add_argument("--emotion", default=None); p.set_defaults(f=cmd_say)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
