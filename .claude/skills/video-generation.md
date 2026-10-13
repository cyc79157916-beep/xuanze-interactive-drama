---
skill: video-generation
description: 已过时，改用 drama-shot-production
trigger: 不再使用
---

> **已被取代（2026-10-13）**：本文的接口、脚本（`video_generator.py`、`video-01` 等）和"张伟版"剧本都已作废，保留只作历史记录。
> 现行流程见 `.claude/skills/drama-shot-production/SKILL.md`（`run_episode.py` / `build_timeline.py` / `post.py` / `check_sync.py`）。

# MiniMax H3 视频生成 Skill（历史版本）

使用MiniMax H3 API为警示教育短剧项目生成视频片段。

## 🎯 触发条件

使用本skill当：
- 用户要求"生成视频"、"制作视频"
- 用户要求"批量生成镜头"
- 用户提到"H3"、"MiniMax"、"视频API"
- 用户要求"测试视频生成"
- 用户要求"下载视频"、"查询视频任务"

## 📋 API配置信息

### 认证信息
- **API Key**: 存储在 `scripts/config/.env` 的 `MINIMAX_API_KEY` 中
- **域名**: `api.minimaxi.com` (中国大陆账户)
- **认证方式**: `Authorization: Bearer {API_KEY}`

### 接口地址
```
创建任务: POST https://api.minimaxi.com/v2/video_generation
查询任务: GET https://api.minimaxi.com/v2/query/video_generation?task_id={task_id}
```

## 🔧 核心参数

### 必需参数
| 参数 | 类型 | 说明 | 示例值 |
|------|------|------|--------|
| `content` | array | prompt数组 | `[{type: "text", text: "描述"}]` |
| `duration` | integer | 时长(秒) | `5` |
| `resolution` | string | 分辨率 | `"768P"` 或 `"2K"` |
| `ratio` | string | 宽高比 | `"16:9"` |

### 支持的分辨率
- ✅ `480P` - 低分辨率
- ✅ `768P` - **推荐，性价比高**
- ✅ `2K` - 高分辨率
- ❌ `720P` - **不支持**

### 支持的宽高比
- `16:9` - 横屏视频（推荐）
- `4:3` - 标准比例
- `1:1` - 正方形
- `3:4` - 竖屏
- `9:16` - 短视频竖屏
- `21:9` - 超宽屏
- `adaptive` - 自适应

## 📝 工具脚本位置

### 主要脚本
- **`scripts/scripts/generate_video.py`** - 完整视频生成工具
- **`scripts/check_video_task.py`** - 查询任务状态
- **`scripts/test_h3_real.py`** - 测试脚本

### 输出目录
- **视频输出**: `output/` 目录
- **命名格式**: `{scene_name}.mp4`

## 🚀 使用方法

### 方法1: 使用Python脚本生成单个视频

```python
from scripts.scripts.generate_video import generate_video

# 生成视频
video_path = generate_video(
    prompt="一个现代化的会议室，阳光透过落地窗洒进来",
    scene_name="meeting_room",
    duration=5,
    resolution="768P",
    ratio="16:9"
)
```

### 方法2: 批量生成（从剧本）

```python
import json
from scripts.scripts.generate_video import generate_video

# 读取剧本
with open('scripts/episode1_shots.json', 'r', encoding='utf-8') as f:
    shots = json.load(f)

# 批量生成
for i, shot in enumerate(shots):
    print(f"正在生成第 {i+1}/{len(shots)} 个镜头...")
    video_path = generate_video(
        prompt=shot['prompt'],
        scene_name=f"ep1_shot_{i+1:03d}",
        duration=shot.get('duration', 5),
        resolution="768P"
    )
    print(f"✓ 已保存: {video_path}")
```

### 方法3: 命令行使用

```bash
cd scripts
python scripts/generate_video.py
```

## 📊 响应格式

### 成功响应
```json
{
  "items": [{
    "task_id": "451541573021985",
    "status": "succeeded",
    "task_info": {
      "content": {
        "url": "https://...",
        "duration": 5,
        "resolution": {
          "width": 1344,
          "height": 768
        }
      }
    },
    "token_num": 162745
  }]
}
```

### 状态说明
- `None` / `"processing"` - 处理中
- `"succeeded"` - 成功
- `"failed"` - 失败

## ⏱️ 生成时间

- **768P, 5秒**: 约 2-4 分钟
- **2K, 5秒**: 约 4-6 分钟
- **768P, 10秒**: 约 3-5 分钟

## 💰 成本估算

| 分辨率 | 时长 | Token消耗 | 估算成本 |
|--------|------|-----------|----------|
| 768P | 5秒 | ~163K | 按官网定价 |
| 2K | 5秒 | ~300K | 按官网定价 |

## 🔍 查询任务状态

```bash
# 方法1: 使用查询脚本
python scripts/check_video_task.py <task_id>

# 方法2: 使用curl
curl -X GET "https://api.minimaxi.com/v2/query/video_generation?task_id=<task_id>" \
  -H "Authorization: Bearer YOUR_API_KEY"
```

## 📝 Prompt编写建议

### 好的prompt特征
✅ **场景描述清晰**
```
一个现代化的办公室会议室，大理石会议桌，落地窗外是城市天际线，
阳光透过百叶窗投下光影，室内光线柔和。
```

✅ **人物动作具体**
```
一位40岁左右的男性中层管理者，身着深色西装，坐在会议桌前，
神情严肃地翻看手中的文件，眉头微皱。
```

✅ **情绪氛围明确**
```
气氛紧张压抑，会议室内只有翻动纸张的声音，墙上的时钟显示下午3点。
```

### 避免的prompt错误
❌ **过于简单**
```
会议室  // 太简略
```

❌ **包含多个场景**
```
先在会议室，然后去餐厅，最后回到办公室  // H3每次只能生成单场景
```

❌ **包含对话**
```
李明说："这怎么办？"  // H3生成的是无声视频
```

## 🎬 工作流程

### 标准视频生成流程

1. **准备prompt** - 编写场景描述
2. **调用API** - 创建生成任务
3. **等待生成** - 轮询查询状态（2-5分钟）
4. **下载视频** - 从OSS URL下载
5. **保存文件** - 存储到output目录

### 批量生成流程

```
1. 读取剧本JSON文件
   └─ episode1_shots.json
   
2. 遍历每个镜头
   ├─ 提取prompt
   ├─ 调用generate_video()
   ├─ 等待完成
   └─ 保存视频
   
3. 收集所有视频路径
   └─ 准备后期剪辑
```

## 🐛 常见问题排查

### 问题1: 401 Unauthorized
**原因**: API Key错误或未配置
**解决**: 检查 `scripts/config/.env` 中的 `MINIMAX_API_KEY`

### 问题2: 400 Bad Request - "missing required parameter"
**原因**: 缺少必需参数
**解决**: 确保包含 `content`, `duration`, `resolution`, `ratio`

### 问题3: 400 Bad Request - "不支持720P"
**原因**: 使用了不支持的分辨率
**解决**: 改用 `480P`, `768P` 或 `2K`

### 问题4: Task状态一直是None
**原因**: 查询URL格式错误
**解决**: 使用查询参数格式 `?task_id=xxx`，不是路径格式 `/xxx`

### 问题5: 下载链接404
**原因**: OSS链接已过期
**解决**: 重新查询任务获取新链接，或立即下载

## 📦 依赖项

```
requests==2.31.0
python-dotenv==1.0.0
```

安装命令:
```bash
pip install requests python-dotenv
```

## 🔐 安全注意事项

1. **API Key保护**
   - ✅ 存储在 `.env` 文件中
   - ✅ 添加 `.env` 到 `.gitignore`
   - ❌ 不要硬编码在代码中
   - ❌ 不要提交到git仓库

2. **下载链接**
   - OSS链接包含临时签名
   - 链接会在一段时间后过期
   - 建议立即下载并保存

## 📚 相关文档

- [MiniMax官方文档](https://platform.minimaxi.com/document/video-generation)
- [H3模型说明](https://platform.minimaxi.com/document/H3)
- 项目剧本: `剧本优化方案-统一版.md`
- 分镜脚本: `scripts/episode1_shots.json` (待创建)

## 🎯 下一步建议

1. **创建分镜脚本JSON** - 将剧本转换为结构化的镜头列表
2. **编写批量生成脚本** - 自动化生成所有镜头
3. **测试不同参数** - 找到最佳的分辨率和时长组合
4. **优化prompt模板** - 根据生成效果改进场景描述
5. **后期剪辑流程** - 使用FFmpeg拼接所有片段
