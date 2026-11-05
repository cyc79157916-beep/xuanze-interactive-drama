# 《冲刺的代价》——四季度业绩冲刺警示教育互动短剧

网格经理版，三集互动剧情，64 条观看路径、9 种结局。当前进入公网 Web 发布与试运行复审阶段。

## 当前交付

- **Workbuddy 公网发布包**：`output/release/冲刺的代价-Workbuddy公网发布包.zip`
- **发布目录**：`output/release/chongci-web/`
- **部署与数据接口说明**：`output/release/chongci-web/部署与数据接口说明.md`
- **清白线送审版**：`output/review/冲刺的代价-清白线送审版.mp4`（6:15）
- **醉驾线送审版**：`output/review/冲刺的代价-醉驾线送审版.mp4`（6:47）
- **送审说明**：`output/review/送审材料说明.md`
- **全量内容审核与修复记录**：`全量内容审核-20261105.md`
- **制作状态记录**：`scripts/shots/项目状态总览.md`

`output/` 不进入 Git；需要移交时请使用上述发布包，不要直接复制整个制作目录。

## 正式版规格

| 项目 | 当前版本 |
|---|---|
| 正式视频 | 68 条：第一集 1 条、第二集 28 条、第三集 39 条路径变体 |
| 画面与音频 | 1344×768，H.264/AAC |
| 剧情 | 64 条路径，9 种结局 |
| 单局时长 | 约 6–7 分钟，不含选择等待；送审版另含选择提示卡 |
| 发布形式 | 纯静态响应式 Web，无前端构建步骤 |
| 人员入口 | 部门名称、姓名登记；不是账号密码认证 |
| 数据统计 | 已预留登记、开始、选择、结局四类 JSON 上报事件 |
| 暂缓功能 | 原生小程序、分享海报、学习心得 |

## 本地验收

在项目根目录运行：

```bash
python -m http.server 8080
```

打开 `http://127.0.0.1:8080/web/index.html`。正式模式关闭跳段按钮、S 键跳段和指定节点入口；验收时可使用：

```text
http://127.0.0.1:8080/web/index.html?debug=1
```

## 重新生成交付物

```bash
python scripts/export_review.py
python scripts/build_release.py
```

发布脚本只提取正式视频、播放页、剧情配置和回顾图片，并生成 SHA-256 清单及 ZIP。不会打包 `.env`、任务状态、测试脚本、旧片或送审视频。

## 测试

```bash
node web/test.js
node web/test_participant.js
python scripts/story_check.py
python scripts/content_check.py
```

当前共 53 项单元测试通过：剧情与资源 48 项、人员登记 5 项。`content_check.py` 另对全部 64 条路径执行内容语义检查，包括条件台词、关键屏幕文字、路径字幕、字幕时间、变体差异及旧片检测。发布前还应验证真实手机、公网 HTTPS、视频 Range 请求和 Workbuddy 数据接口写入。

## 制作入口

- 拍摄：`scripts/run_episode.py`
- 后期：`scripts/build_timeline.py`、`scripts/build_nodes.py`、`scripts/post.py`
- 质检：`scripts/lint_lines.py`、`scripts/scan_frames.py`、`scripts/check_sync.py`、`scripts/story_check.py`、`scripts/content_check.py`
- 送审导出：`scripts/export_review.py`
- 发布打包：`scripts/build_release.py`

早期剧本、15 分钟方案、真人拍摄方案、工具开发总结等文档仅作历史参考；当前进度以本文件和 `scripts/shots/项目状态总览.md` 为准。
