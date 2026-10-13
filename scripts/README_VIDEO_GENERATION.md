# 🎬 视频生成 Skill 使用指南

本文档说明如何使用 MiniMax H3 视频生成 Skill 为警示教育短剧项目生成视频。

## 📁 文件结构

```
.claude/skills/
└── video-generation.md          # Skill定义文档

scripts/
├── video_generator.py            # 核心生成器模块
├── examples.py                   # 使用示例
├── example_shots.json            # 示例镜头JSON
└── config/
    └── .env                      # API配置文件

output/                           # 生成的视频输出目录
```

## 🚀 快速开始

### 1. 配置API Key

确保 `scripts/config/.env` 文件包含你的API Key：

```env
MINIMAX_API_KEY=sk-cp-your-api-key-here
```

### 2. 生成单个视频

```python
from scripts.video_generator import generate_video

# 最简单的方式
video_path = generate_video(
    prompt="一个现代化的办公室会议室，阳光透过落地窗洒进来",
    scene_name="meeting_room"
)

print(f"视频已保存: {video_path}")
```

### 3. 批量生成视频

```python
from scripts.video_generator import batch_generate_from_json

# 从JSON文件批量生成
results = batch_generate_from_json("scripts/example_shots.json")

print(f"成功生成 {len([r for r in results if r])} 个视频")
```

### 4. 运行示例

```bash
cd scripts
python examples.py
```

## 📝 使用场景

### 场景1: 在Claude Code中调用

当你在对话中说：

> "请生成第一集的前5个镜头"

Claude会自动：
1. 读取 `.claude/skills/video-generation.md`
2. 调用 `video_generator.py`
3. 批量生成视频
4. 返回生成结果

### 场景2: Python脚本中使用

```python
from scripts.video_generator import VideoGenerator

# 创建生成器实例
generator = VideoGenerator()

# 生成视频
video_path = generator.generate(
    prompt="夜晚的城市街道，霓虹灯闪烁",
    scene_name="night_scene",
    duration=5,
    resolution="768P",
    ratio="16:9"
)
```

### 场景3: 命令行使用

```bash
# 运行测试
cd scripts
python video_generator.py

# 查看示例
python examples.py
```

## 🎯 完整工作流

### 步骤1: 准备剧本JSON

创建 `episode1_shots.json`：

```json
[
  {
    "scene_name": "ep1_shot_001",
    "prompt": "办公大楼外景，清晨的阳光",
    "duration": 5,
    "resolution": "768P",
    "ratio": "16:9"
  },
  {
    "scene_name": "ep1_shot_002",
    "prompt": "会议室内部，管理者们在开会",
    "duration": 5
  }
]
```

### 步骤2: 批量生成

```python
from scripts.video_generator import batch_generate_from_json

results = batch_generate_from_json("scripts/episode1_shots.json")
```

### 步骤3: 检查输出

生成的视频保存在 `output/` 目录：

```
output/
├── ep1_shot_001.mp4
├── ep1_shot_002.mp4
└── ...
```

### 步骤4: 后期处理

使用FFmpeg拼接视频：

```bash
# 创建文件列表
cat > filelist.txt << EOF
file 'output/ep1_shot_001.mp4'
file 'output/ep1_shot_002.mp4'
EOF

# 拼接视频
ffmpeg -f concat -safe 0 -i filelist.txt -c copy output/episode1_complete.mp4
```

## 📊 参数说明

### 必需参数

| 参数 | 类型 | 说明 | 示例 |
|------|------|------|------|
| `prompt` | str | 场景描述 | "办公室会议室" |
| `scene_name` | str | 场景名称（文件名） | "meeting_room" |

### 可选参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `duration` | int | 5 | 视频时长（秒） |
| `resolution` | str | "768P" | 分辨率（480P/768P/2K） |
| `ratio` | str | "16:9" | 宽高比 |

### 支持的分辨率

- ✅ `480P` - 低分辨率，速度快
- ✅ `768P` - **推荐**，性价比最高
- ✅ `2K` - 高分辨率，效果好但慢
- ❌ `720P` - **不支持**

### 支持的宽高比

- `16:9` - 横屏视频（推荐）
- `4:3` - 标准比例
- `1:1` - 正方形
- `9:16` - 竖屏短视频
- `21:9` - 电影宽屏
- `adaptive` - 自适应

## ⏱️ 生成时间与成本

| 配置 | 生成时间 | Token消耗 | 适用场景 |
|------|----------|-----------|----------|
| 768P, 5秒 | 2-4分钟 | ~163K | **推荐配置** |
| 768P, 10秒 | 3-5分钟 | ~300K | 较长场景 |
| 2K, 5秒 | 4-6分钟 | ~300K | 高清需求 |

**批量生成建议**：
- 10个5秒镜头 ≈ 30-40分钟
- 30个5秒镜头 ≈ 1.5-2小时
- 建议夜间批量运行

## 💡 Prompt编写技巧

### ✅ 好的Prompt

```
一个现代化的企业会议室，大理石会议桌，
墙上挂着"业绩冲刺"红色横幅，
十几位中层管理者坐在会议桌周围，
神情严肃，气氛紧张。
阳光透过百叶窗投下斑驳的光影。
```

**特征**：
- 场景描述具体
- 包含环境细节
- 描述人物状态
- 提供情绪氛围

### ❌ 不好的Prompt

```
会议室开会
```

**问题**：
- 过于简单
- 缺少细节
- 无法生成丰富画面

### 📝 Prompt模板

**场景类型1: 建筑外景**
```
{时间}的{地点}，{建筑特征}，
{环境描述}，{人物活动}，
{氛围描述}。
```

**场景类型2: 室内场景**
```
{房间类型}内部，{装修风格}，
{家具陈设}，{灯光描述}，
{人物位置和动作}，{情绪氛围}。
```

**场景类型3: 人物特写**
```
特写镜头：{人物描述}，{年龄外貌}，
{服装}，{表情动作}，
{周围环境细节}，{心理状态}。
```

## 🔍 API方法详解

### VideoGenerator类

```python
from scripts.video_generator import VideoGenerator

generator = VideoGenerator(api_key="可选，默认从.env读取")
```

#### 方法1: create_task()

创建视频生成任务

```python
task_id = generator.create_task(
    prompt="场景描述",
    duration=5,
    resolution="768P",
    ratio="16:9"
)
```

#### 方法2: query_status()

查询任务状态

```python
task_info = generator.query_status(task_id)
status = task_info.get("status")  # None/processing/succeeded/failed
```

#### 方法3: wait_for_completion()

等待任务完成

```python
task_info = generator.wait_for_completion(
    task_id,
    max_wait=600,        # 最大等待600秒
    check_interval=10    # 每10秒检查一次
)
```

#### 方法4: download_video()

下载视频文件

```python
video_path = generator.download_video(
    url="视频OSS URL",
    save_path=Path("output/video.mp4")
)
```

#### 方法5: generate()

一键生成（完整流程）

```python
video_path = generator.generate(
    prompt="场景描述",
    scene_name="文件名",
    duration=5,
    resolution="768P",
    ratio="16:9"
)
```

#### 方法6: batch_generate()

批量生成

```python
shots = [
    {"prompt": "...", "scene_name": "shot_1"},
    {"prompt": "...", "scene_name": "shot_2"}
]

results = generator.batch_generate(shots)
```

### 便捷函数

```python
# 快速生成单个视频
from scripts.video_generator import generate_video

video_path = generate_video(
    prompt="场景描述",
    scene_name="文件名"
)

# 从JSON批量生成
from scripts.video_generator import batch_generate_from_json

results = batch_generate_from_json("shots.json")
```

## 🐛 故障排除

### 问题1: 401 Unauthorized

**错误信息**: `创建任务失败: 401`

**解决方法**:
1. 检查 `scripts/config/.env` 文件是否存在
2. 确认 `MINIMAX_API_KEY` 配置正确
3. 验证API Key是否有效

### 问题2: 400 Bad Request

**错误信息**: `不支持720P`

**解决方法**:
改用支持的分辨率：`480P`, `768P`, `2K`

### 问题3: 任务超时

**错误信息**: `等待超时（600秒）`

**解决方法**:
1. 延长 `max_wait` 时间
2. 手动查询任务状态
3. 检查网络连接

```python
# 延长等待时间
generator.wait_for_completion(task_id, max_wait=900)

# 手动查询
task_info = generator.query_status(task_id)
print(task_info)
```

### 问题4: 下载失败

**错误信息**: `下载视频失败: 404`

**原因**: OSS链接已过期

**解决方法**:
重新查询任务获取新链接

```python
task_info = generator.query_status(task_id)
new_url = task_info["task_info"]["content"]["url"]
generator.download_video(new_url, save_path)
```

## 📚 相关文档

- **Skill定义**: `.claude/skills/video-generation.md`
- **核心模块**: `scripts/video_generator.py`
- **使用示例**: `scripts/examples.py`
- **官方文档**: [MiniMax H3 API](https://platform.minimaxi.com/document/video-generation)

## 🎯 下一步

1. **编写完整剧本JSON** - 将三集剧本转换为结构化镜头列表
2. **测试不同参数** - 找到最佳的分辨率/时长组合
3. **优化Prompt** - 根据生成效果调整场景描述
4. **批量生成所有镜头** - 自动化生成整部短剧
5. **后期剪辑** - 使用FFmpeg拼接和配音

## 💬 技术支持

遇到问题时，可以：

1. 查看 `.claude/skills/video-generation.md` 了解完整说明
2. 运行 `python scripts/examples.py` 查看使用示例
3. 在Claude Code中询问：
   - "如何生成视频？"
   - "视频生成失败怎么办？"
   - "如何批量生成镜头？"

---

**最后更新**: 2026-10-12  
**版本**: 1.0.0  
**项目**: 四季度业绩冲刺警示教育短剧
