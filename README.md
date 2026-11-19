# 《选择》——警示教育互动短剧

网格经理版，三集互动剧情，64 条观看路径、9 种结局。`20261118-release20` 完成全量台词价值导向复核，将违规诱导明确为个别人员行为，强化留存线索、代驾安全、主动担责和改正导向；保留 `release19` 的单位/部门分组、随机设备编号与人员绑定、同设备换人拦截和离线补绑，不采集 IP 或硬件信息，不作为考核依据。

## 当前交付

- **Workbuddy 公网发布包**：`output/release/选择-Workbuddy公网发布包.zip`
- **发布目录**：`output/release/chongci-web/`
- **部署与数据接口说明**：`output/release/部署与数据接口说明.md`
- **清白线送审版**：`output/review/选择-清白线送审版.mp4`
- **醉驾线送审版**：`output/review/选择-醉驾线送审版.mp4`
- **送审说明**：`output/review/送审材料说明.md`
- **全量内容审核与修复记录**：`全量内容审核-20261105.md`
- **终审及独立审核修复记录**：`最终审核-20261106.md`
- **上线前最终审核与修复记录**：`最终审核-20261116.md`
- **线下学习配套材料**：`线下学习配套材料.md`
- **制作状态记录**：`scripts/shots/项目状态总览.md`

`output/` 不进入 Git；需要移交时请使用上述发布包，不要直接复制整个制作目录。AI 原始镜头和音频缓存不可复现，必须另行归档备份，不能只依赖 Git 或重新生成。

## 正式版规格

| 项目 | 当前版本 |
|---|---|
| 正式视频 | 68 条：第一集 1 条、第二集 28 条、第三集 39 条路径变体 |
| 画面与音频 | 1344×768，H.264/AAC |
| 剧情 | 64 条路径，9 种结局 |
| 单局时长 | 约 6–7 分钟，不含选择等待；送审版另含选择提示卡 |
| 第一集时长 | 实际约 3:16（196 秒），已经多轮终审确认可接受，验收上限 200 秒 |
| 发布形式 | 纯静态响应式 Web，无前端构建步骤 |
| 人员入口 | 单位/部门分组下拉选择、姓名登记；不是账号密码认证 |
| 数据统计 | 单位/部门和姓名仅用于学习完成登记，不用于考核；个人选择和结局不上传；播放错误独立匿名；失败时本机暂存并自动补传 |
| 暂缓功能 | 原生小程序、分享海报、学习心得、手机专用码率（按最新意见暂缓） |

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

发布脚本先运行全部剧情、内容和人员测试，再提取正式视频、播放页、剧情配置和回顾图片，生成 SHA-256 清单及 ZIP。不会打包 `.env`、任务状态、测试脚本、旧片、送审视频、部署说明或调试入口。

## 制作环境

- Windows + Python 3.13；依赖见 `requirements.txt`，可用 `pip install -r requirements.txt` 安装。
- FFmpeg 使用 `imageio_ffmpeg` 自带可执行文件，无需单独配置 PATH。
- 字幕使用微软雅黑：`C:/Windows/Fonts/msyh.ttc`、`msyhbd.ttc`。
- 修改分镜只改现行 `scripts/shots/episode{N}.json`，不要运行落后的 `scripts/storyboard_src/gen_episode2.py` 或 `gen_episode3.py`；第一集时间线只手改必要位置。
- 修改 `output/` 前必须完整备份原始制作目录。

## 测试

```bash
node web/test.js
node web/test_participant.js
node web/test_event_store.js
node web/test_cloud_client.js
node web/test_device_binding.js
python scripts/story_check.py
python scripts/content_check.py
```

当前共 147 项单元测试通过：剧情与资源 63 项、人员登记 11 项、本机事件队列 38 项、云服务客户端 24 项、设备绑定 11 项。新增测试覆盖全部 64 条路径的第三集回顾数量、关键选择②和排列顺序、选择③留存线索，以及设备编号稳定、同人复用、换人拦截、离线补绑和旧事件兼容。`content_check.py` 另对全部 64 条路径执行内容语义检查，并校验本轮修订台词及废止表述。`20261118-release20` 完成全量台词复核和受影响视频更新，保留随机设备编号与人员绑定、全屏自动隐出和移动端播放兜底；真实云端绑定写入、真机播放和视频 Range 请求仍需继续验收。

## 制作入口

- 拍摄：`scripts/run_episode.py`
- 后期：`scripts/build_timeline.py`、`scripts/build_nodes.py`、`scripts/post.py`
- 质检：`scripts/lint_lines.py`、`scripts/scan_frames.py`、`scripts/check_sync.py`、`scripts/story_check.py`、`scripts/content_check.py`
- 送审导出：`scripts/export_review.py`
- 发布打包：`scripts/build_release.py`

早期剧本、15 分钟方案、真人拍摄方案、工具开发总结等文档仅作历史参考；当前进度以本文件和 `scripts/shots/项目状态总览.md` 为准。
