#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成只含正式资源的 Workbuddy 静态 Web 发布目录和 ZIP 包。"""

import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
RELEASE_ROOT = OUT / "release"
DEST = RELEASE_ROOT / "chongci-web"
ZIP = RELEASE_ROOT / "冲刺的代价-Workbuddy公网发布包.zip"
VERSION = "20261108-qa1"

ROOT_INDEX = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="robots" content="noindex,nofollow">
<title>冲刺的代价 · 互动短剧</title>
<script>location.replace("./web/index.html" + location.search + location.hash);</script>
</head>
<body><a href="./web/index.html">进入《冲刺的代价》互动短剧</a></body>
</html>
"""

DEPLOYMENT = """# 《冲刺的代价》Workbuddy 部署与数据接口说明

## 发布内容

这是纯静态 Web 发布包，无需 Node.js、Python 或前端构建。入口为根目录 `index.html`，会跳转到 `web/index.html`。

- 68 条正式视频：第一集 1 条、第二集 28 条、第三集 39 条路径变体。
- 64 条观看路径、9 种结局。
- 人员登记字段：部门名称、姓名。
- 发布包不提供调试跳段、S 键跳段或指定节点入口。

## 上传到 Workbuddy

1. 解压 ZIP，将解压后的全部文件和目录上传到静态站点根目录，保持目录结构不变。
2. 将站点绑定到公网域名并启用 HTTPS。
3. 确认服务器对 `.mp4` 返回 `video/mp4`，并支持 HTTP Range 分段请求，否则手机端拖动和续播可能异常。
4. 打开域名根地址，应出现部门、姓名登记页。
5. 用测试人员信息完整走通一条路线后，再开放正式访问。

本地检查可在发布目录运行 `python -m http.server 8080`，访问 `http://127.0.0.1:8080/`。本地服务只用于功能检查，不代表公网 HTTPS 和 Range 配置已验收。

## 人员信息与数据统计

页面通过官方 WorkBuddy Cloud SDK 写入本应用云数据库，不包含数据库账号或管理密钥。`web/config.js` 仅保存云服务工具返回的 publicConfig。实名事件写入 `training_identity_events`，匿名选择、结局和播放错误写入 `training_anonymous_events`；两张表对浏览器仅开放新增，不开放查询、修改或删除。

所有事件先保存到本机 `localStorage`，上传成功后才逐条删除。网络恢复或下次打开时会尝试补传，结局页显示完成记录是否已上报；全局“清除本机记录”会同时清除人员信息和播放进度。人员会话使用 `sessionStorage`，不含姓名的播放进度使用 `localStorage`。“切换人员”不会删除待上传事件，也不会删除已入库的云端事件。

### 上报事件

- `participant_registered`：人员登记成功，含部门和姓名。
- `session_started`：开始观看或重新开始，含部门和姓名。
- `choice_made`：作出一次互动选择，使用独立匿名会话，不含姓名。
- `ending_reached`：到达结局页，使用独立匿名会话，不含姓名。
- `video_error`：视频加载失败，使用独立匿名会话，只含节点和错误码。
- `session_completed`：学习完成，含部门、姓名、累计播放秒数和节点序列，不含选择或结局。

选择和结局只用于匿名汇总，不与实名事件共用会话 ID，匿名事件时间仅保留日期。启用云端上报前，必须由负责人明确保存期限、数据负责人和访问权限，并同步更新页面告知。

云端请求超时为 15 秒，失败不阻断观看。两张云端表都必须有 `event_id` 字段，并对 `event_id` 建唯一索引去重；不要再用 `session_id + event + occurred_at` 作为匿名事件唯一键。正式开放前需用真实页面确认多次选择、完成记录和匿名结局均已入库。

### JSON 示例

```json
{
  "schema_version": 1,
  "release_version": "20261108-qa1",
  "event": "choice_made",
  "event_id": "浏览器生成的事件唯一ID",
  "occurred_at": "2026-11-08",
  "session_id": "浏览器生成的随机匿名会话ID",
  "story_title": "冲刺的代价·网格经理版（互动版）",
  "data": {
    "choice_no": "①",
    "label": "婉拒",
    "score_delta": 5,
    "score": 65
  }
}
```

`ending_reached` 的 `data` 包含 `ending`、`score` 和 `choices`，不包含 `participant`；`session_completed` 的 `data` 包含 `completed`、`watched_seconds` 和 `nodes`。

## 验收与更新

- 每次修改后重新运行项目根目录的 `python scripts/build_release.py`，不要手工向发布目录混入旧视频。
- `manifest.json` 记录发布文件的大小和 SHA-256，可用于核对上传完整性。
- 送审视频不属于 Web 运行资源，位于项目 `output/review/`，不包含在本 ZIP 中。
"""


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def copy(source, relative):
    target = DEST / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)


def main():
    checks = [
        [sys.executable, str(ROOT / "scripts" / "content_check.py")],
        [sys.executable, str(ROOT / "scripts" / "story_check.py")],
        ["node", "web/test.js"],
        ["node", "web/test_participant.js"],
        ["node", "web/test_event_store.js"],
        ["node", "web/test_cloud_client.js"],
    ]
    for command in checks:
        subprocess.run(command, cwd=ROOT, check=True)
    videos = [OUT / "final" / "ep1_full.mp4"]
    obsolete = {"ep2_e2_05.mp4", "ep2_e2_06D.mp4", "ep2_e2_06Q.mp4"}
    videos += sorted(p for p in (OUT / "final").glob("ep2_*.mp4") if p.name not in obsolete)
    videos += sorted((OUT / "final").glob("ep3_*.mp4"))
    assert len(videos) == 68, f"正式视频数量异常：{len(videos)}"
    assert sum(p.name.startswith("ep2_") for p in videos) == 28
    assert sum(p.name.startswith("ep3_") for p in videos) == 39
    assert all(p.is_file() and p.stat().st_size > 0 for p in videos)
    recaps = [OUT / "_refs" / f"recap_c{i}.jpg" for i in range(1, 7)]
    assert all(p.is_file() for p in recaps)

    if DEST.exists():
        shutil.rmtree(DEST)
    DEST.mkdir(parents=True)
    for name in ("index.html", "engine.js", "player.js", "participant.js", "config.js", "event-store.js", "cloud-client.js"):
        copy(ROOT / "web" / name, f"web/{name}")
    copy(ROOT / "scripts" / "shots" / "story.json", "scripts/shots/story.json")
    copy(ROOT / "web" / "vendor" / "workbuddy-cloud-sdk.global.js", "web/vendor/workbuddy-cloud-sdk.global.js")
    for source in videos:
        copy(source, f"output/final/{source.name}")
    for source in recaps:
        copy(source, f"output/_refs/{source.name}")
    copy(OUT / "_refs" / "ep1_3-01_1.0.jpg", "output/_refs/ep1_3-01_1.0.jpg")
    (DEST / "index.html").write_text(ROOT_INDEX, encoding="utf-8")
    player = DEST / "web" / "player.js"
    source = player.read_text(encoding="utf-8")
    debug_line = 'const DEBUG = params.get("debug") === "1";'
    assert debug_line in source
    player.write_text(source.replace(debug_line, "const DEBUG = false;"), encoding="utf-8")
    (RELEASE_ROOT / "部署与数据接口说明.md").write_text(DEPLOYMENT, encoding="utf-8")

    files = sorted(p for p in DEST.rglob("*") if p.is_file())
    manifest = {
        "release_version": VERSION,
        "video_count": len(videos),
        "file_count_excluding_manifest": len(files),
        "bytes_excluding_manifest": sum(p.stat().st_size for p in files),
        "files": [{"path": p.relative_to(DEST).as_posix(), "bytes": p.stat().st_size,
                   "sha256": sha256(p)} for p in files],
    }
    (RELEASE_ROOT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    ZIP.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ZIP, "w") as archive:
        for path in files:
            compression = zipfile.ZIP_STORED if path.suffix.lower() == ".mp4" else zipfile.ZIP_DEFLATED
            archive.write(path, path.relative_to(DEST).as_posix(), compress_type=compression)
    checksum = sha256(ZIP)
    ZIP.with_suffix(".sha256").write_text(f"{checksum}  {ZIP.name}\n", encoding="utf-8")
    print(f"发布目录：{DEST}")
    print(f"ZIP：{ZIP}")
    print(f"文件：{len(files)}，视频：{len(videos)}，ZIP：{ZIP.stat().st_size / 1048576:.1f} MiB")
    print(f"SHA-256：{checksum}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
