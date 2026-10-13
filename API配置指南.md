# API 配置指南

## 🔑 如何配置 minimax API Key

### 方法1：直接告诉我（推荐）

**直接在对话中发送**：
```
我的minimax API Key是：sk-xxxxxxxxxxxx
```

我会立即帮你配置好并测试。

### 方法2：手动创建配置文件

1. 在 `scripts/config/` 目录创建 `.env` 文件
2. 复制以下内容并填入您的API Key：

```env
# minimax配置
MINIMAX_API_KEY=sk-你的API_Key
MINIMAX_GROUP_ID=你的Group_ID（如果有）
MINIMAX_H3_ENDPOINT=https://api.minimaxi.com/v1/video_generation
MINIMAX_TTS_ENDPOINT=https://api.minimaxi.com/v1/t2a_v2

# 其他配置
OUTPUT_DIR=../../output
VIDEO_QUALITY=high
AUDIO_FORMAT=mp3
```

---

## 📋 需要的信息

### minimax API 通常需要：

1. **API Key** (必需)
   - 格式：`sk-xxxxxxxxxxxxx`
   - 在哪找：minimax控制台 → API管理 → API密钥

2. **Group ID** (可能需要)
   - 某些API需要提供Group ID
   - 在哪找：minimax控制台 → 基本信息

---

## 🧪 测试计划

配置好API Key后，我会：

1. **测试API连接**
   - 验证API Key是否有效
   - 检查H3视频生成API是否可用
   - 检查TTS配音API是否可用

2. **生成测试镜头**（选2-3个关键镜头）
   - 镜头1：会议室场景（测试场景生成）
   - 镜头8：张晓婷特写（测试人物表情）
   - 镜头15：夜晚卧室（测试光影效果）

3. **评估结果**
   - 视频质量如何？
   - 人物一致性如何？
   - 生成速度多快？
   - 单镜头成本多少？

---

## 💡 如何告诉我API Key

### ✅ 推荐方式（最简单）

直接在对话中发送：
```
我的API Key是：sk-xxxxxxxxxxxxx
```

我会：
1. 立即创建 `.env` 文件
2. 配置好所有参数
3. 运行测试脚本
4. 生成1-2个测试镜头
5. 告诉你结果

### 安全提示

- ✅ API Key只在本地项目使用，不会上传
- ✅ 我创建的 `.env` 文件会自动被 `.gitignore` 忽略
- ✅ 测试完成后，您可以随时删除或更换API Key

---

## 📞 下一步

**请告诉我您的 minimax API Key**，格式：

```
我的API Key是：sk-xxxxxxxxxxxxx
我的Group ID是：xxxxx（如果有的话）
```

我会立即：
1. 配置好 `.env` 文件
2. 测试API连接
3. 生成1-2个测试镜头给您看效果

---

**准备就绪，等待您的API Key！** 🚀