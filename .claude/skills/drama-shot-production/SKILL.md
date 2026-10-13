---
name: drama-shot-production
description: 《冲刺的代价》警示教育短剧的镜头生产流程。从分镜 JSON 用 MiniMax H3 生成视频镜头，然后审片、重拍、配音、合成样片，最后核对音画同步。用户说"拍/生成/重拍某几个镜头""做下一段""合成样片/粗剪/出片""字幕和声音对不上"时使用。
---

# 短剧镜头生产流程

所有命令都**在项目根目录单条运行**：`python scripts/<脚本>.py …`。前面不要加 `cd`、环境变量前缀或 `sleep`，脚本自己处理 UTF-8 和路径。
API Key 在 `scripts/config/.env`，客户端会自己读。**不要读取或打印这个文件。**

## 数据源（改哪里）

| 内容 | 文件 | 说明 |
|---|---|---|
| 分镜和提示词 | `scripts/shots/episode{N}.json` | 以 JSON 为准。`第一集-分镜脚本.md` **不是自动生成的**，改提示词时要把 md 里同一段文字一起改 |
| 人物描述 | `scripts/shots/characters.json` | style、negative 两段会自动拼进每条提示词 |
| 固定脸模 | `scripts/characters/<id>/ref_front.png` | 只有这个文件进仓库，候选图不进 |
| 角色音色 | `scripts/shots/voices.json` | 唯一来源。改完要重跑台词预检 |
| 后期手工补充 | `scripts/shots/post_overrides_ep{N}.json` | 排名表数据、屏幕四角坐标、换用旧版视频、音量微调 |
| 任务记录 | `scripts/state/tasks.json` | 不进仓库。每镜的 task_id、提示词、token、`history`（历次重拍） |
| 产物 | `output/` | 不进仓库。镜头 `ep1_1-04.mp4`，旧版 `_takeN.mp4`，审片图在 `_review/`，成片在 `final/` |

## 每段的生产循环

1. **核对提示词（不花钱）**：`python scripts/run_episode.py prompt 1-06 1-07 …`
   对照下面「提示词经验」逐条检查，有问题先改 JSON 和 md。
2. **台词预检**（改了台词或音色才需要）：`python scripts/lint_lines.py --episode 1`
   每镜台词不超过 4.5 秒，开头留 0.3 秒、结尾留 0.2 秒。TTS 结果有缓存，已合成过的不再计费。
3. **生成**：`python scripts/run_episode.py shot 1-06 1-07 …`，用后台方式运行。
   - 每镜 5 秒，约 **16.3 万 token**（162,745），渲染 2–5 分钟。一次提交多个会并行渲染。
   - 已经下载过的镜头会自动跳过，不重复扣费。
4. **审片**：用 `side_by_side.py` 生成对比图，看过后发给用户。
   - 锁脸：`python scripts/side_by_side.py output/_review/X.jpg scripts/characters/zhang_xiaoting/ref_front.png output/ep1_1-04.mp4@0.5 output/ep1_1-04.mp4@4.8 --labels "脸模,@0.5s,@4.8s"`
   - 一段的总览：每镜取一帧，`--height 300`
   - 逐镜检查：脸和服装是否与脸模一致；有没有人看镜头；背景和同场景的其他镜头接不接得上；动作对不对；单人镜头里有没有多出来的人。
5. **重拍**：`python scripts/run_episode.py shot 1-04 --force`
   - 上一版自动存为 `ep1_1-04_take1.mp4`，旧的任务记录放进 `tasks.json` 的 `history`。
   - **每镜最多重拍 1 次**（只改提示词）。还不行就停下来，把几个版本的对比图发给用户，由用户决定，不要连续烧额度。
   - 改用旧版不花钱：在 overrides 的 `shots.ep1_1-04` 里写 `"video": "ep1_1-04_take1.mp4"`。
6. **屏幕镜头**（大屏、手机）：
   - 用 `python scripts/extract_frames.py output/ep1_1-02.mp4 "0,2.5,5"` 抽帧，用 OpenCV 找暗色外框的四个角（顺序：左上、右上、右下、左下），往里收 6–8 像素。
   - 写进 overrides 的 `screens`。固定机位只需一组关键帧；屏幕前有人遮挡时才加 `key` 抠像。
7. **合成**：
   ```
   python scripts/build_timeline.py --shots 1-01:1-11 --out final/ep1_seg1.mp4 --name seg1
   python scripts/post.py scripts/shots/post_ep1_seg1.json
   python scripts/check_sync.py scripts/shots/post_ep1_seg1.json
   ```
   - `build_timeline` 打印"没有对应音效"时，到 `sfx_synth.py` 里补一个占位音效，再在 `build_timeline.py` 的 `SFX` 表里加关键词。
   - `check_sync` 报"不同步"的片子**不要发给用户**，先查原因。
   - 合成后再抽几帧，看字幕位置、屏幕贴图、色调。
8. **收尾**：
   - 提交 git：说明写进 `scripts/state/commitN.txt`，再用 `git commit -F`（比 heredoc 稳）；`output/` 不进仓库。
   - 把审片结论、用户的决定、token 用量更新到记忆文件。

## 提示词经验（H3 实测）

- **风格**：不要写"正襟危坐、画面干净、自然克制"，拍出来像样板间。要写清动作、道具和光线，比如看手机、记笔记、保温杯、窗帘、空调柜机。
- **同一场景的背景要写同一套具体陈设**，否则 H3 会自己换地方（1-04 第一版的背景变成了大办公区）。第一集的写法：
  - 会议室：米色窗帘、阴天灰白窗光、立式空调柜机、桌上的保温杯和文件夹、日光灯冷白
  - 走廊：浅灰地砖、白墙、绿植、饮水机、走廊尽头的大窗透进阴天白光
- **单人镜头**：写"画面里只有她一个人"，对方写成"画面外身旁的人"。如果写出对方的名字，H3 会把这个人画进来，但没有参考图，脸就不对。1-09、1-10 这样写后都只有一个人。
- **"笔记本"有歧义**：H3 会画成笔记本电脑（1-07、1-09、1-11 她抱着的是银色笔记本电脑）。要纸本就写"纸质笔记本"，要电脑就写"笔记本电脑"。
- **"不要做某个动作"常被忽略**："笔尖停住，没有在写字"连拍两次，她都在写字。尽量直接写成要做的动作，否则就只能接受。
- **能锁住脸的条件**：中近景、特写效果好；全景里脸只有几十个像素，只能靠服装和发型认人。带参考图不加价，每镜最多 9 张，顺序对应提示词里的"图片1、图片2…"。两人同框（1-07、1-08、1-11）时两张脸都能锁住。
- **描述人物**：年龄词基本没用；性别、脸型、发型、眼镜有用。脸模上的淡斑会被放大成明显的雀斑（用户已接受，当作张晓婷的特征）。
- **屏幕上的字**：H3 生成的屏幕文字都是乱码，一律后期贴图。带屏幕的镜头要正对屏幕、固定机位、前面没人遮挡。
- **人数**：H3 数不准，写"七八个同事"这种说法。
- **制服**：带制服的脸模会出现乱码文字和水印，所以脸模穿纯色衣服，制服写在镜头提示词里。
- 负面提示里固定有"人物不看镜头、不对镜头微笑"（`characters.json`）。

## 后期要点

- **音画同步**：每段音轨要用静音补满到画面长度；音频先拼 PCM（`c{k}.wav`），最后只编码一次 AAC，这两点 `post.py` 都已处理。
  - 只要改动 `mux` 或 `concat`，必须跑 `check_sync.py` 复测。它模拟播放器顺序解码，再用音量包络做互相关来定位每句台词，容差 ±0.1 秒。
  - 用 ffmpeg 按时间戳检测静音，**看不出**这类问题。
- **字幕样式**由 `build_timeline.py` 按台词自动选：说话人是"旁白"用 narration，标注"内心"的用 inner，其余用 dialogue。镜头的 `subtitle` 字段用 place 样式，显示 0–3 秒。
- **音效**按 `audio` 字段里的关键词自动对应 `output/audio/sfx/*.wav`：鼠标/点击、心跳、敲、叮/提示音、铃、关门/摔门、椅子、高跟鞋、脚步。对不上的会打印提示。背景乐铺满整段，有人说话时自动压低。
- **音乐接口**对本账号不可用（HTTP 410 / 2153）。现在用 `sfx_synth.py` 合成的占位音效；换成真实素材时，用同名文件覆盖即可。
- **TTS 限流**：超限会返回错误码 1002，客户端会自动退避重试。不要同时跑多个 TTS 脚本。
- **中文路径**：OpenCV 打不开中文路径。脚本都会先切到 `output/`，再用 ASCII 相对路径读写；新写的脚本也要这样做。

## 环境与权限

- ffmpeg 用 `imageio_ffmpeg` 自带的那个，`python scripts/run_episode.py env` 可以一键体检。
- 自动模式的安全检查报 "temporarily unavailable" 或 "Stage 2 classifier error"，多半是临时故障，原样重试即可。一直失败的话，改用 Edit/Write/Read 工具完成同样的事。
- 视频下载链接约 43 小时后过期，脚本生成后会立刻下载。

## 成本参考

- 每个 H3 镜头 162,745 token，带不带参考图都一样。第一集 34 个 H3 镜头约 553 万 token，全剧（加上互动分支）约 141 镜。
- TTS 按字符计费，很便宜，而且有缓存。后期合成不花钱。
