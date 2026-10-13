# minimax API 端点问题分析

## 🔍 问题

API调用返回 `404 page not found`，说明endpoint地址不正确。

## 📋 当前使用的端点

```
H3视频: https://api.minimax.chat/v1/video/generation
TTS配音: https://api.minimax.chat/v1/tts
```

## 💡 可能的正确端点

minimax的API端点可能是以下几种：

### 方案1：minimaxi.com 域名
```
https://api.minimaxi.com/v1/video_generation
https://api.minimaxi.com/v1/t2a_v2
```

### 方案2：不同的路径
```
https://api.minimax.chat/v1/video_generation
https://api.minimax.chat/v1/t2a
```

### 方案3：H3专用端点
```
https://api.minimax.chat/v1/h3/generate
https://api.minimax.chat/v1/audio/generate
```

## 🔧 解决方案

### 请帮我确认以下信息：

1. **在minimax控制台的哪里可以看到API文档？**
   - 通常在：控制台 → API文档 → 接口地址

2. **您订阅的是哪个产品？**
   - [ ] minimax H3 (视频生成)
   - [ ] minimax TTS (语音合成)
   - [ ] 其他

3. **控制台是否显示了具体的endpoint地址？**
   - 请复制粘贴控制台显示的API端点地址

## 📞 我需要的信息

**请告诉我**：

1. minimax控制台显示的**视频生成API**地址是什么？
2. minimax控制台显示的**语音合成API**地址是什么？

**或者**：

- 能否截图minimax控制台的API文档页面？
- 能否提供minimax的API文档链接？

---

## 🚀 快速解决方案

如果您能提供正确的endpoint地址，我会：

1. 立即更新 `.env` 配置
2. 重新测试API连接
3. 生成第一个测试镜头

**格式示例**：
```
视频生成API地址：https://api.minimaxi.com/v1/xxxx
语音合成API地址：https://api.minimaxi.com/v1/yyyy
```

---

等待您的反馈！🙏
