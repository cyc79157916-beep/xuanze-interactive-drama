# 《冲刺的代价》AI数字人版技术方案

> **制作方式**：AI数字人 + minimax H3视频生成 + minimax配音  
> **版本**：v1.0  
> **日期**：2026年10月  
> **状态**：待实施

---

## 一、技术方案概述

### 1.1 核心技术栈

| 技术层 | 技术选型 | 说明 |
|--------|---------|------|
| **视频生成** | **minimax H3 API** | AI视频生成，支持文本转视频 |
| **配音** | **minimax TTS API** | AI语音合成，支持多角色音色 |
| **前端框架** | Vue.js 3 + TypeScript | 互动界面 |
| **视频播放** | Video.js | 支持分段播放、互动暂停 |
| **状态管理** | Pinia | 廉洁值、标志位管理 |
| **构建工具** | Vite | 快速开发构建 |
| **部署** | Web应用 + 微信小程序 | 双端覆盖 |

### 1.2 制作流程

```
剧本分镜 → 角色建模 → 场景设计 → H3视频生成 → 配音合成 → 视频剪辑 → 互动开发 → 测试上线
   3天        2天        2天        5天          2天        3天        7天       3天
```

**总周期：约4周**

---

## 二、minimax H3 视频生成方案

### 2.1 H3 API能力

根据minimax H3的能力，可以：
- 输入文本prompt，生成对应的视频片段
- 支持角色形象定制
- 支持场景控制
- 支持镜头运动

### 2.2 角色建模策略

**8个主要角色**的数字人形象：

| 角色 | 形象描述（供H3生成） | 音色特征 |
|------|---------------------|---------|
| **林峰（主角）** | 男性，38岁，中等身材，短发，穿白色衬衫+西裤，气质稳重但略显疲惫，戴眼镜 | 沉稳、略带焦虑 |
| **孙总** | 男性，45岁，微胖，短发，穿深色西装，商人气质，圆脸 | 圆滑、老练 |
| **老赵** | 男性，40岁，中等身材，短发，穿浅色衬衫，精明世故的表情 | 油滑、快语速 |
| **苏晴（妻子）** | 女性，35岁，长发，穿居家休闲装，气质温婉贤惠 | 温柔、关切 |
| **纪检组长** | 男性，50岁，短发，穿深色制服，表情严肃，不苟言笑 | 严肃、有威严 |
| **市公司总经理** | 男性，55岁，白发，穿深色西装，威严，略显严厉 | 威严、快速 |
| **老张（退休老领导）** | 男性，65岁，花白头发，穿便装，慈祥但正直 | 慈祥、语重心长 |
| **林小雨（女儿）** | 女童，9岁，扎马尾，穿校服或休闲装，天真活泼 | 童声、天真 |

### 2.3 场景设计（7个主要场景）

每个场景需要预先设计好描述prompt：

**场景1：市公司会议室**
```
现代化会议室，U型会议桌，大屏幕显示业绩排名，冷色调灯光，
严肃的办公氛围，墙上挂着公司标志
```

**场景2：林峰办公室**
```
中等大小的办公室，木制办公桌，桌上有电脑、文件、茶杯，
背后是书架，窗外是城市景观，中性色调
```

**场景3：高档会所包间**
```
奢华的中式包间，圆桌，精美的餐具，墙上挂着山水画，
暖黄色灯光，高档装修
```

**场景4：家庭客厅**
```
温馨的家庭客厅，布艺沙发，茶几，电视，墙上挂着全家福，
暖色调灯光，温馨氛围
```

**场景5：纪检组办公室**
```
简朴的办公室，办公桌，档案柜，墙上挂着党旗和廉政标语，
冷色调灯光，严肃氛围
```

**场景6：法庭**
```
庄严的法庭，审判席，被告席，旁听席，国徽悬挂，
冷色调，庄严肃穆
```

**场景7：公路夜景（新增酒驾场景）**
```
夜晚的城市道路，路灯昏黄，车内视角，可见方向盘和仪表盘，
窗外是模糊的街景
```

### 2.4 H3视频生成工作流

**单个镜头生成流程**：

```python
# 伪代码示例
import minimax_h3

# 1. 定义镜头
shot = {
    "character": "林峰，38岁男性，白衬衫，疲惫神情",
    "scene": "办公室，木制桌子，背后书架",
    "action": "林峰坐在办公桌前，看着电脑屏幕，揉太阳穴",
    "camera": "中景，固定镜头",
    "duration": 5  # 秒
}

# 2. 生成视频
video_clip = minimax_h3.generate_video(
    prompt=f"{shot['character']} in {shot['scene']}, {shot['action']}",
    duration=shot['duration'],
    style="realistic",  # 写实风格
    aspect_ratio="16:9"
)

# 3. 保存视频片段
video_clip.save(f"shots/shot_001.mp4")
```

**批量生成策略**：
- 第一集27个镜头，分批生成
- 每个场景的多个镜头保持角色和场景一致性
- 预估生成时间：每个5秒镜头约需5-10分钟

---

## 三、minimax 配音方案

### 3.1 音色配置

为8个角色配置不同的音色：

```javascript
const voiceConfig = {
  林峰: {
    voice_id: "male_calm_001",  // 男性、沉稳
    speed: 1.0,
    pitch: 0,
    emotion: "neutral"
  },
  孙总: {
    voice_id: "male_mature_001",  // 男性、成熟
    speed: 0.9,
    pitch: -2,
    emotion: "friendly"
  },
  老赵: {
    voice_id: "male_energetic_001",  // 男性、活泼
    speed: 1.1,
    pitch: 1,
    emotion: "excited"
  },
  苏晴: {
    voice_id: "female_gentle_001",  // 女性、温柔
    speed: 0.95,
    pitch: 2,
    emotion: "caring"
  },
  纪检组长: {
    voice_id: "male_serious_001",  // 男性、严肃
    speed: 0.85,
    pitch: -3,
    emotion: "serious"
  },
  市公司总经理: {
    voice_id: "male_authoritative_001",  // 男性、威严
    speed: 0.9,
    pitch: -2,
    emotion: "angry"
  },
  老张: {
    voice_id: "male_elder_001",  // 男性、长者
    speed: 0.85,
    pitch: -1,
    emotion: "wise"
  },
  林小雨: {
    voice_id: "female_child_001",  // 女童
    speed: 1.1,
    pitch: 5,
    emotion: "happy"
  }
}
```

### 3.2 配音生成流程

```javascript
// 配音生成函数
async function generateVoice(text, character) {
  const config = voiceConfig[character];
  
  const audio = await minimax.tts.generate({
    text: text,
    voice_id: config.voice_id,
    speed: config.speed,
    pitch: config.pitch,
    emotion: config.emotion
  });
  
  return audio;
}

// 批量生成对话配音
const dialogues = [
  { character: "市公司总经理", text: "东区林峰，你这个排名怎么回事？" },
  { character: "林峰", text: "我……" },
  // ...更多对话
];

for (let dialogue of dialogues) {
  const audio = await generateVoice(dialogue.text, dialogue.character);
  audio.save(`audio/${dialogue.character}_${index}.mp3`);
}
```

---

## 四、剧情优化：增加酒醉驾内容

### 4.1 新增场景：第二集结尾（替换原CP4）

**原设计**：第二集结尾是"林峰的最后抉择"（坚守 vs 孤注一掷）

**新增优化**：在第二集中插入**酒后聚餐 + 酒驾诱惑**场景

---

### 4.2 新增场景剧本：酒后驾车（第二集4:00-5:00）

**场景：晚上，高档会所门口**

*林峰和孙总、老赵等人从会所出来，略有醉意。*

**孙总**（拍林峰肩膀）：  
"林经理，今天聊得不错！那个项目的事，你回去好好考虑考虑。"

**林峰**（有些晕）：  
"好的，孙总。"

**老赵**（也有点醉）：  
"老林，你开车来的？还能开吗？"

**林峰**（摆手）：  
"没事，就喝了三杯，清醒着呢。"

---

**镜头：林峰车内（POV视角）**

*林峰坐进驾驶座，发动汽车。视线微微模糊（模拟微醺视角）。*

**内心独白**：  
"就三杯白酒，还好。离家就10分钟，应该没事……"

*正准备挂挡，手机响起。妻子来电。*

**苏晴**（电话里）：  
"老公，饭吃完了吗？我给你热了汤，回来喝。"

**林峰**：  
"快到了，10分钟就到家。"

---

**互动选择点：酒后如何回家？**

```
┌───────────────────────────────┐
│ A. 叫代驾                      │
│ "我喝了酒，不能开车。"         │
│ 立即打开手机叫代驾。           │
│ [廉洁值+10，守住底线]          │
└───────────────────────────────┘

┌───────────────────────────────┐
│ B. 自己开车回家                │
│ "就10分钟路程，没事的。"       │
│ 自己开车上路。                 │
│ [廉洁值-20，触发"酒驾标志"]    │
└───────────────────────────────┘

┌───────────────────────────────┐
│ C. 让朋友代开                  │
│ "老赵，你帮我开回去吧。"       │
│ 请没喝酒的朋友代驾。           │
│ [廉洁值+5]                     │
└───────────────────────────────┘
```

---

**【如果选择B：自己开车】**

**镜头：车辆行驶（夜晚公路）**

*林峰的车驶入主干道。前方突然出现交警查酒驾的临时检查点。*

**音效**：警笛声"呜——"

**画面**：交警挥手示意停车。

---

**镜头：交警查车**

**交警**（严肃）：  
"您好，请配合吹气检测。"

**林峰**（心里一沉）：  
"我……好的。"

**音效**："滴——"（酒精测试仪报警声）

**交警**：  
"您的血液酒精含量为132mg/100ml，已达到醉驾标准。请下车，跟我们走一趟。"

**林峰**（脸色惨白，瘫坐在驾驶座）。

---

**镜头：画面切黑**

**字幕浮现**：
```
2026年10月×日  23:47
××路口
林峰因醉酒驾驶被刑事立案
```

**旁白**（低沉、悔恨）：  
"就10分钟的路……就三杯酒……我以为没事。可是，法律不讲'以为'。"

---

**第二集结尾（强制进入最严重结局线）**

*画面：纪检组办公室，组长看到公安机关的通报。*

**纪检组长**（严肃）：  
"林峰……醉驾。这不是违纪问题了，这是犯罪。"

**字幕**：  
"醉驾，一票否决。无论之前表现如何，结局已定。"

**黑屏，第三集预告**：  
"一杯酒，毁掉一生。第三集，《代价》。"

---

### 4.3 结局C的酒驾路径优化

**原结局C（受贿路径）**：
- 收受财物 → 被调查 → 受贿罪 → 判刑3年

**新增结局C-2（酒驾路径）**：
- 醉酒驾驶 → 被查获 → 危险驾驶罪 → 判刑（拘役6个月） + 开除党籍

**两条路径可合并为最严重结局**：
- 如果既受贿又酒驾 → 数罪并罚，刑期更长

**警示总结强化酒驾一票否决**：
> "醉驾，血液酒精含量超过80mg/100ml即构成犯罪。不分距离远近、不论'就一杯'。这是党纪国法的红线，触之必严惩。"

**引用法规**：
- 《中华人民共和国刑法》第133条之一（危险驾驶罪）
- 《中国共产党纪律处分条例》第33条（因犯罪受刑罚的处分）

---

## 五、视频制作详细流程

### 5.1 分镜拆解（第一集示例）

**第一集共27个镜头**，每个镜头需要：
1. H3视频生成prompt
2. 配音文本
3. 时长控制
4. 镜头衔接设计

**示例：镜头1（会议室全景）**

```json
{
  "shot_id": "EP1_S01_001",
  "duration": 10,
  "h3_prompt": "Modern conference room, U-shaped desk, large screen showing performance rankings, seven managers sitting seriously, cold lighting, professional atmosphere",
  "camera": "Wide shot, dolly in slowly",
  "audio": "background_office.mp3",
  "voiceover": null
}
```

**示例：镜头3（总经理讲话）**

```json
{
  "shot_id": "EP1_S01_003",
  "duration": 20,
  "h3_prompt": "55-year-old male manager in dark suit, white hair, stern expression, sitting at head of table, pointing at screen, angry gesture",
  "camera": "Medium shot, fixed",
  "audio": "background_office.mp3",
  "dialogue": {
    "character": "市公司总经理",
    "text": "东区林峰！你这个排名怎么回事？连续三个季度垫底！78%的完成率，同比还下降12%！你们东区是不是不想干了？",
    "emotion": "angry"
  }
}
```

### 5.2 制作批处理脚本

创建自动化脚本，批量生成视频和配音：

```python
# scripts/generate_episode.py

import minimax_h3
import minimax_tts
import json

# 加载分镜脚本
with open('scripts/episode1_shots.json', 'r', encoding='utf-8') as f:
    shots = json.load(f)

# 批量生成
for shot in shots:
    print(f"生成镜头：{shot['shot_id']}")
    
    # 1. 生成视频
    video = minimax_h3.generate_video(
        prompt=shot['h3_prompt'],
        duration=shot['duration'],
        camera=shot['camera']
    )
    video.save(f"output/videos/{shot['shot_id']}.mp4")
    
    # 2. 生成配音（如果有对话）
    if 'dialogue' in shot:
        audio = minimax_tts.generate(
            text=shot['dialogue']['text'],
            voice_id=voiceConfig[shot['dialogue']['character']],
            emotion=shot['dialogue']['emotion']
        )
        audio.save(f"output/audio/{shot['shot_id']}.mp3")
    
    print(f"✓ {shot['shot_id']} 完成")

print("第一集全部镜头生成完毕！")
```

### 5.3 视频后期剪辑

使用FFmpeg或视频编辑软件（如Adobe Premiere / DaVinci Resolve）：

**剪辑流程**：
1. 导入所有生成的视频片段
2. 按时间线排列
3. 添加配音音轨
4. 添加背景音乐
5. 添加音效（电话铃声、门声、警笛等）
6. 添加字幕
7. 调色统一
8. 添加转场效果
9. 在互动选择点插入暂停标记
10. 导出分段视频（按选择分支）

---

## 六、互动功能开发

### 6.1 技术架构

```
┌─────────────────────────────────────┐
│  前端展示层 (Vue.js 3)               │
│  - VideoPlayer 视频播放组件          │
│  - ChoiceCard 选择卡片组件           │
│  - SummaryView 结局总结组件          │
└─────────────────┬───────────────────┘
                   │
┌─────────────────┴───────────────────┐
│  状态管理层 (Pinia)                  │
│  - integrityValue (廉洁值)           │
│  - flags (标志位)                    │
│  - choices (选择记录)                │
└─────────────────┬───────────────────┘
                   │
┌─────────────────┴───────────────────┐
│  视频资源层                          │
│  - EP1_A.mp4 (第一集选择A后的视频)   │
│  - EP1_B.mp4 (第一集选择B后的视频)   │
│  - EP2_A_A.mp4 (第二集选A再选A)     │
│  - ...                              │
└─────────────────────────────────────┘
```

### 6.2 视频分段策略

**为了实现互动，需要根据选择点拆分视频**：

**第一集视频结构**：
```
EP1_intro.mp4           (0:00-3:30, 到选择点1)
  ├─ EP1_choice1_A.mp4  (选A后的剧情, 3:30-4:30)
  ├─ EP1_choice1_B.mp4  (选B后的剧情)
  └─ EP1_choice1_C.mp4  (选C后的剧情)
       ↓
EP1_bridge.mp4          (4:30-4:50, 到选择点2)
  ├─ EP1_choice2_A.mp4  (选A后的剧情)
  ├─ EP1_choice2_B.mp4  (选B后的剧情)
  └─ EP1_choice2_C.mp4  (选C后的剧情)
       ↓
EP1_ending.mp4          (第一集结尾悬念, 统一)
```

**视频命名规则**：
- `EP{集数}_{阶段}_{选择路径}.mp4`
- 例：`EP2_choice3_B.mp4` = 第二集，选择点3，选了B选项后的视频

### 6.3 播放逻辑代码

```javascript
// VideoPlayer.vue
import { ref, computed } from 'vue'
import { useGameStore } from '@/stores/game'

const gameStore = useGameStore()
const currentVideo = ref(null)
const showChoices = ref(false)

// 播放视频
function playVideo(videoPath) {
  currentVideo.value = videoPath
  const video = document.getElementById('video-player')
  video.src = videoPath
  video.play()
  
  // 监听视频播放结束
  video.onended = () => {
    if (isChoicePoint()) {
      showChoices.value = true  // 显示选择卡片
      video.pause()
    } else {
      playNextSegment()
    }
  }
}

// 处理选择
function makeChoice(option) {
  gameStore.recordChoice(currentChoicePoint, option)
  gameStore.updateIntegrity(option.effect)
  
  // 播放对应的视频分支
  const nextVideo = getVideoPath(option.id)
  showChoices.value = false
  playVideo(nextVideo)
}

// 根据选择历史获取视频路径
function getVideoPath(choiceId) {
  const path = gameStore.getChoicePath()  // 如 "A_B"
  return `/videos/EP${episode}_${segment}_${path}.mp4`
}
```

---

## 七、开发排期（4周）

### Week 1：剧本与角色准备（5个工作日）

**Day 1-2**：
- ✅ 完成第二、三集详细剧本（含酒驾场景）
- ✅ 拆解全部分镜（约80个镜头）
- ✅ 编写每个镜头的H3 prompt

**Day 3**：
- ✅ 设计8个角色的数字人形象（详细描述）
- ✅ 设计7个场景的视觉风格
- ✅ 准备音色配置表

**Day 4-5**：
- ✅ 编写所有对话脚本
- ✅ 标注配音情感（angry/calm/sad等）
- ✅ 准备背景音乐、音效素材

---

### Week 2：AI内容生成（5个工作日）

**Day 1-3**：
- ⏳ 使用minimax H3批量生成视频片段（约80个镜头）
- ⏳ 每天生成约25-30个镜头
- ⏳ 边生成边检查质量，不合格的重新生成

**Day 4-5**：
- ⏳ 使用minimax TTS批量生成配音（约150条对话）
- ⏳ 调整音色、语速、情感参数
- ⏳ 生成内心独白旁白

---

### Week 3：后期制作（5个工作日）

**Day 1-2**：
- ⏳ 视频剪辑（按分支路径组装）
- ⏳ 配音与视频对齐（口型匹配）
- ⏳ 添加背景音乐

**Day 3**：
- ⏳ 添加音效（电话铃、门声、警笛、心跳等）
- ⏳ 添加字幕
- ⏳ 统一调色

**Day 4**：
- ⏳ 添加特效（选择卡片动画、字幕效果）
- ⏳ 在选择点插入暂停标记
- ⏳ 导出分段视频

**Day 5**：
- ⏳ 视频压缩优化（控制文件大小）
- ⏳ 质量检查
- ⏳ 准备所有视频资源

---

### Week 4：互动开发与测试（5个工作日）

**Day 1-2**：
- ⏳ 前端开发（Vue.js）
  - VideoPlayer组件
  - ChoiceCard组件
  - 状态管理
  - 结局判定逻辑

**Day 3**：
- ⏳ 视频资源集成
- ⏳ 互动逻辑联调
- ⏳ 结局总结页面

**Day 4**：
- ⏳ 全流程测试
  - 测试所有选择路径
  - 测试3种结局
  - 测试海报生成

**Day 5**：
- ⏳ 修复bug
- ⏳ 性能优化
- ⏳ 准备上线

---

## 八、成本预算（AI方案）

| 项目 | 明细 | 费用 |
|------|------|------|
| **minimax H3 API** | 80个镜头 × 5秒 × 单价 | 预估1.5-2万 |
| **minimax TTS API** | 150条配音 × 单价 | 预估0.3-0.5万 |
| **后期制作** | 视频剪辑、音效、字幕 | 0.5万 |
| **前端开发** | Vue.js开发、测试 | 1万 |
| **服务器部署** | 阿里云/腾讯云 | 0.2万 |
| **其他** | 背景音乐版权、杂费 | 0.3万 |
| **合计** | | **3.8-4.5万** |

**相比真人拍摄（11万）节省约60%！**

---

## 九、API调用示例代码

### 9.1 minimax H3 视频生成

```python
import requests
import json

MINIMAX_API_KEY = "your_api_key_here"
H3_API_URL = "https://api.minimax.com/v1/video/generation"

def generate_video(prompt, duration=5, aspect_ratio="16:9"):
    """
    使用minimax H3生成视频
    """
    headers = {
        "Authorization": f"Bearer {MINIMAX_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "prompt": prompt,
        "duration": duration,
        "aspect_ratio": aspect_ratio,
        "style": "realistic",
        "quality": "high"
    }
    
    response = requests.post(H3_API_URL, headers=headers, json=payload)
    
    if response.status_code == 200:
        result = response.json()
        video_url = result['data']['video_url']
        return video_url
    else:
        raise Exception(f"API调用失败: {response.text}")

# 使用示例
prompt = """
38-year-old male manager in white shirt, sitting at wooden desk in office, 
looking at computer screen with tired expression, rubbing temples, 
background with bookshelf, realistic style
"""

video_url = generate_video(prompt, duration=5)
print(f"视频生成成功：{video_url}")
```

### 9.2 minimax TTS 配音生成

```python
import requests

TTS_API_URL = "https://api.minimax.com/v1/tts"

def generate_voice(text, voice_id="male_calm_001", speed=1.0, emotion="neutral"):
    """
    使用minimax TTS生成配音
    """
    headers = {
        "Authorization": f"Bearer {MINIMAX_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "text": text,
        "voice_id": voice_id,
        "speed": speed,
        "emotion": emotion,
        "format": "mp3"
    }
    
    response = requests.post(TTS_API_URL, headers=headers, json=payload)
    
    if response.status_code == 200:
        result = response.json()
        audio_url = result['data']['audio_url']
        return audio_url
    else:
        raise Exception(f"TTS调用失败: {response.text}")

# 使用示例
text = "东区林峰，你这个排名怎么回事？连续三个季度垫底！"
audio_url = generate_voice(text, voice_id="male_authoritative_001", emotion="angry")
print(f"配音生成成功：{audio_url}")
```

---

## 十、下一步行动

### 立即启动的工作

1. **提供minimax API密钥**（您需要提供）
2. **完成第二、三集剧本**（我来编写）
3. **编写全部分镜脚本**（包含H3 prompt）
4. **准备开发环境**（安装依赖、配置API）

### 本周待办

- [ ] 完成第二集详细剧本（含酒驾场景）
- [ ] 完成第三集详细剧本（三种结局）
- [ ] 拆解全部80个镜头
- [ ] 编写批处理脚本
- [ ] 测试minimax API（生成测试镜头）

---

> **准备就绪，等待您提供API密钥后即可开始制作！**
