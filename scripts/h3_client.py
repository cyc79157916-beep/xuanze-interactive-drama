#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MiniMax 统一客户端（取代 scripts/ 下零散的 20 多个试验脚本）

- 脸模：image-01 文生图（用于固定人物形象）
- 视频：MiniMax-H3，POST /v2/video_generation，固定人脸走 content[] 里的 role=reference_image
- 任务提交后立刻落盘到 scripts/state/tasks.json，中途中断不会重复扣费
- API Key 只从 scripts/config/.env 读取，任何地方都不打印
"""

import base64
import json
import mimetypes
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
STATE_DIR = ROOT / "scripts" / "state"
RAW_DIR = STATE_DIR / "raw"
TASKS_FILE = STATE_DIR / "tasks.json"
OUTPUT_DIR = ROOT / "output"

load_dotenv(ROOT / "scripts" / "config" / ".env")

BASE = "https://api.minimaxi.com"
VIDEO_CREATE = f"{BASE}/v2/video_generation"
VIDEO_QUERY = f"{BASE}/v2/query/video_generation"
IMAGE_CREATE = f"{BASE}/v1/image_generation"
VIDEO_MODEL = "MiniMax-H3"
IMAGE_MODEL = "image-01"

DONE = {"succeeded", "success", "completed", "finished"}
FAILED = {"failed", "fail", "error", "cancelled", "canceled"}


def _headers():
    key = os.getenv("MINIMAX_API_KEY")
    if not key:
        raise RuntimeError("scripts/config/.env 里没有 MINIMAX_API_KEY")
    return {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}


def _shorten(obj, limit=160):
    """落盘前截断超长字符串（data URL 等），避免日志里塞满 base64"""
    if isinstance(obj, dict):
        return {k: _shorten(v, limit) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_shorten(v, limit) for v in obj]
    if isinstance(obj, str) and len(obj) > limit and not obj.startswith("http"):
        return obj[:limit] + f"...<{len(obj)} chars>"
    return obj


def _find(obj, key):
    """递归查找第一个名为 key 的值"""
    if isinstance(obj, dict):
        if key in obj and obj[key] is not None:
            return obj[key]
        for v in obj.values():
            r = _find(v, key)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = _find(v, key)
            if r is not None:
                return r
    return None


def _all_urls(obj, out=None):
    """收集响应里所有 http(s) 字符串"""
    out = [] if out is None else out
    if isinstance(obj, dict):
        for v in obj.values():
            _all_urls(v, out)
    elif isinstance(obj, list):
        for v in obj:
            _all_urls(v, out)
    elif isinstance(obj, str) and obj.startswith("http"):
        out.append(obj)
    return out


def to_data_url(path: Path) -> str:
    """按文件头识别真实格式（接口返回的图常是 JPEG，但本地按 .png 保存）"""
    raw = Path(path).read_bytes()
    if raw[:3] == b"\xff\xd8\xff":
        mime = "image/jpeg"
    elif raw[:8] == b"\x89PNG\r\n\x1a\n":
        mime = "image/png"
    elif raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        mime = "image/webp"
    elif raw[:4] == b"RIFF" and raw[8:12] == b"WAVE":
        mime = "audio/wav"
    elif raw[:3] == b"ID3" or (raw[0] == 0xFF and raw[1] & 0xE0 == 0xE0):
        mime = "audio/mp3"          # 不能写 audio/mpeg：H3 按子类型判断扩展名，报 audio format ".mpeg" not allowed
    else:
        mime = mimetypes.guess_type(str(path))[0] or "image/png"
    return f"data:{mime};base64," + base64.b64encode(raw).decode()


def image_part(src, role="reference_image") -> dict:
    """本地文件 -> Data URL；http(s) 地址 -> 原样使用"""
    url = src if str(src).startswith("http") else to_data_url(Path(src))
    return {"type": "image_url", "image_url": {"url": url}, "role": role}


def audio_part(src, role="reference_audio") -> dict:
    """参考音频（音色）：WAV/MP3，单段 2–15 秒，最多 3 段、总长 ≤ 15 秒；只能用在多模态参考模式"""
    url = src if str(src).startswith("http") else to_data_url(Path(src))
    return {"type": "audio_url", "audio_url": {"url": url}, "role": role}


# ------------------------------------------------------------------ 任务登记
def load_tasks() -> dict:
    if TASKS_FILE.exists():
        return json.loads(TASKS_FILE.read_text(encoding="utf-8"))
    return {}


def save_task(shot_id: str, **fields) -> dict:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    tasks = load_tasks()
    tasks.setdefault(shot_id, {}).update(fields)
    TASKS_FILE.write_text(json.dumps(tasks, ensure_ascii=False, indent=2), encoding="utf-8")
    return tasks[shot_id]


def archive_take(shot_id: str):
    """重拍前归档上一版：视频改名为 <id>_take<N>.mp4，旧任务记录移入该镜头的 history。返回归档后的视频路径"""
    tasks = load_tasks()
    old = tasks.get(shot_id)
    if not old:
        return None
    history = old.pop("history", [])
    moved = None
    src = Path(old["video_path"]) if old.get("video_path") else None
    if src and src.exists():
        moved = src.with_name(f"{shot_id}_take{len(history) + 1}{src.suffix}")
        src.rename(moved)
        old["video_path"] = str(moved)
    history.append(old)
    tasks[shot_id] = {"history": history}
    TASKS_FILE.write_text(json.dumps(tasks, ensure_ascii=False, indent=2), encoding="utf-8")
    return moved


# ------------------------------------------------------------------ 文生图（脸模）
def generate_image(prompt, *, aspect_ratio="3:4", n=1, subject_ref=None, save_dir: Path, stem: str):
    """生成图片并下载到 save_dir，返回本地路径列表。subject_ref 为已有人脸图（保持同一张脸）。"""
    payload = {
        "model": IMAGE_MODEL,
        "prompt": prompt,
        "aspect_ratio": aspect_ratio,
        "response_format": "url",
        "n": n,
        "prompt_optimizer": False,
    }
    if subject_ref:
        url = subject_ref if str(subject_ref).startswith("http") else to_data_url(Path(subject_ref))
        payload["subject_reference"] = [{"type": "character", "image_file": url}]

    r = requests.post(IMAGE_CREATE, headers=_headers(), json=payload, timeout=120)
    data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    base = data.get("base_resp", {})
    if r.status_code != 200 or base.get("status_code", 0) != 0:
        raise RuntimeError(f"图片生成失败 HTTP {r.status_code}: {_shorten(data) or r.text[:300]}")

    urls = (data.get("data") or {}).get("image_urls") or []
    if not urls:
        raise RuntimeError(f"响应里没有 image_urls: {_shorten(data)}")

    save_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, u in enumerate(urls, 1):
        p = save_dir / f"{stem}_{i}.png"
        p.write_bytes(requests.get(u, timeout=120).content)
        paths.append(p)
    return paths


# ------------------------------------------------------------------ H3 视频
def submit_video(shot_id, text, *, refs=(), audios=(), duration=5, resolution="768P", ratio="16:9") -> str:
    """提交一个镜头，返回 task_id，并立刻登记。refs 为人脸参考图路径/URL，按顺序对应 提示词里的 图片1、图片2…；
    audios 为参考音频（角色音色），按顺序对应 提示词里的 音频1、音频2…"""
    content = [{"type": "text", "text": text}] + [image_part(p) for p in refs] + [audio_part(a) for a in audios]
    payload = {
        "model": VIDEO_MODEL,
        "content": content,
        "duration": duration,
        "resolution": resolution,
        "ratio": ratio,
    }
    r = requests.post(VIDEO_CREATE, headers=_headers(), json=payload, timeout=180)
    try:
        data = r.json()
    except ValueError:
        data = {"_raw": r.text[:300]}
    task_id = data.get("task_id") or _find(data, "task_id") or _find(data, "id")
    if r.status_code != 200 or not task_id:
        raise RuntimeError(f"提交失败 HTTP {r.status_code}: {_shorten(data)}")

    save_task(
        shot_id,
        task_id=str(task_id),
        status="submitted",
        submitted_at=time.strftime("%Y-%m-%d %H:%M:%S"),
        refs=[str(p) for p in refs],
        audios=[str(a) for a in audios],
        duration=duration,
        resolution=resolution,
        ratio=ratio,
        prompt=text,
    )
    return str(task_id)


def query_task(task_id: str) -> dict:
    """返回 {status, video_url, raw}；兼容 items/task/data 几种已见过的响应结构"""
    r = requests.get(VIDEO_QUERY, params={"task_id": task_id}, headers=_headers(), timeout=60)
    if r.status_code != 200:
        return {"status": None, "video_url": None, "raw": {"http": r.status_code, "body": r.text[:300]}}
    data = r.json()

    node = data
    items = data.get("items")
    if isinstance(items, list) and items:
        node = next((i for i in items if str(i.get("task_id") or i.get("id")) == str(task_id)), items[0])

    status = str(_find(node, "status") or "").lower() or None

    # 优先取 .mp4 链接，其次取 content 下的 url
    urls = _all_urls(node)
    video_url = next((u for u in urls if ".mp4" in u.split("?")[0]), None)
    if not video_url:
        c = _find(node, "content")
        video_url = _find(c, "url") if isinstance(c, (dict, list)) else None
    return {"status": status, "video_url": video_url, "raw": data, "node": node}


def wait_and_download(shot_id: str, *, poll=10, timeout=1200, out_dir: Path = OUTPUT_DIR) -> Path:
    """阻塞等待单个镜头完成并下载；成功返回本地路径"""
    info = load_tasks()[shot_id]
    task_id = info["task_id"]
    t0 = time.time()
    last = None
    first_dumped = False
    while time.time() - t0 < timeout:
        q = query_task(task_id)
        if not first_dumped:
            RAW_DIR.mkdir(parents=True, exist_ok=True)
            (RAW_DIR / f"{shot_id}_first_poll.json").write_text(
                json.dumps(_shorten(q["raw"]), ensure_ascii=False, indent=2), encoding="utf-8"
            )
            first_dumped = True
        if q["status"] != last:
            print(f"  [{shot_id}] {int(time.time() - t0):>4}s  状态: {q['status']}", flush=True)
            last = q["status"]
        if q["status"] in DONE:
            RAW_DIR.mkdir(parents=True, exist_ok=True)
            (RAW_DIR / f"{shot_id}.json").write_text(
                json.dumps(_shorten(q["raw"]), ensure_ascii=False, indent=2), encoding="utf-8"
            )
            if not q["video_url"]:
                raise RuntimeError(f"{shot_id} 已完成但没找到视频地址，原始响应见 {RAW_DIR / (shot_id + '.json')}")
            out_dir.mkdir(parents=True, exist_ok=True)
            path = out_dir / f"{shot_id}.mp4"
            path.write_bytes(requests.get(q["video_url"], timeout=300).content)
            save_task(shot_id, status="downloaded", video_path=str(path),
                      token_num=(q["node"].get("usage") or {}).get("total_tokens"))
            return path
        if q["status"] in FAILED:
            RAW_DIR.mkdir(parents=True, exist_ok=True)
            (RAW_DIR / f"{shot_id}.json").write_text(
                json.dumps(_shorten(q["raw"]), ensure_ascii=False, indent=2), encoding="utf-8"
            )
            save_task(shot_id, status="failed")
            raise RuntimeError(f"{shot_id} 生成失败，原始响应见 {RAW_DIR / (shot_id + '.json')}")
        time.sleep(poll)
    raise TimeoutError(f"{shot_id} 等待超过 {timeout}s（任务仍在后台，可稍后重新查询）")
