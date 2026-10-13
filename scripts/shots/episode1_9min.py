#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
《冲刺的代价》第一集《压力》分镜脚本 - 9分钟精简版
网格经理版 + 酒驾场景

总时长: 3分钟
镜头数: 15个
场景数: 4个
"""

# 角色配音配置
VOICE_CONFIG = {
    "张晓婷": {
        "voice_id": "female_young_gentle",
        "speed": 1.0,
        "pitch": 0,
        "emotion": "neutral"
    },
    "片区经理": {
        "voice_id": "male_middle_serious",
        "speed": 0.95,
        "pitch": -1,
        "emotion": "angry"
    },
    "李娜": {
        "voice_id": "female_young_energetic",
        "speed": 1.05,
        "pitch": 1,
        "emotion": "friendly"
    },
    "老公": {
        "voice_id": "male_young_tired",
        "speed": 0.98,
        "pitch": 0,
        "emotion": "sad"
    },
    "婆婆": {
        "voice_id": "female_elder",
        "speed": 0.9,
        "pitch": -1,
        "emotion": "caring"
    },
    "小王": {
        "voice_id": "male_middle_sly",
        "speed": 1.1,
        "pitch": 0,
        "emotion": "persuasive"
    },
    "刘阿姨": {
        "voice_id": "female_elder_warm",
        "speed": 0.92,
        "pitch": 0,
        "emotion": "warm"
    },
    "旁白": {
        "voice_id": "male_narrator",
        "speed": 0.9,
        "pitch": -2,
        "emotion": "serious"
    }
}

# 第一集分镜列表
EPISODE1_SHOTS = [

    # ==================== 场景1: 业绩压力 (0:00-0:45, 4个镜头) ====================

    {
        "shot_id": "EP1_S01_001",
        "scene": "场景1: 业绩压力",
        "duration": 8,
        "h3_prompt": """
Wide shot of modern office meeting room, rectangular conference table with 8 people sitting,
large LED screen on wall displaying performance ranking chart with red highlighting on bottom rows,
fluorescent lighting, professional serious atmosphere, cold color tone,
camera slowly dolly in from door perspective, realistic style, 4K quality
""",
        "camera": "Wide shot, dolly in slowly",
        "audio_bg": "office_meeting_ambience.mp3",
        "dialogue": None,
        "voiceover": None,
        "subtitle": "某片区办公室，周例会"
    },

    {
        "shot_id": "EP1_S01_002",
        "scene": "场景1: 业绩压力",
        "duration": 6,
        "h3_prompt": """
Close-up shot of LED screen showing performance ranking table,
Chinese text readable: ranking numbers 1-5, names, numbers for broadband and 5G packages, completion rates,
row 4 highlighted in red showing "张晓婷 18 22 38%",
sharp focus on the red highlighted row, professional data visualization style
""",
        "camera": "Close-up, fixed",
        "audio_bg": None,
        "dialogue": None,
        "voiceover": None,
        "subtitle": "业绩排名：张晓婷倒数第二，完成率38%"
    },

    {
        "shot_id": "EP1_S01_003",
        "scene": "场景1: 业绩压力",
        "duration": 18,
        "h3_prompt": """
Medium shot of 45-year-old Chinese male manager in dark suit standing at head of table,
short hair, stern expression, pointing at screen with serious gesture, angry face,
office background with other staff members blurred in background,
fluorescent lighting, professional atmosphere, realistic style
""",
        "camera": "Medium shot, fixed",
        "audio_bg": "office_meeting_ambience.mp3",
        "dialogue": {
            "character": "片区经理",
            "text": "张晓婷！你这个月才完成18个宽带？李娜都50个了！四季度是全年最后冲刺，完不成任务就扣绩效！",
            "emotion": "angry"
        },
        "voiceover": None,
        "subtitle": None
    },

    {
        "shot_id": "EP1_S01_004",
        "scene": "场景1: 业绩压力",
        "duration": 13,
        "h3_prompt": """
Close-up of 28-year-old Chinese female office worker, ponytail hairstyle, white shirt,
sitting at conference table, head slightly down, stressed worried expression, sweating,
hands clasped tightly on table, office background blurred,
soft lighting on face showing anxiety, realistic detailed face, 4K quality
""",
        "camera": "Close-up, fixed",
        "audio_bg": "office_meeting_ambience.mp3",
        "dialogue": {
            "character": "片区经理",
            "text": "人家李娜怎么做的，你多学学！下周再看不到起色，我们得谈谈了！",
            "emotion": "angry"
        },
        "voiceover": {
            "character": "张晓婷",
            "text": "（内心）怎么办……还差42个宽带，28个套餐……",
            "emotion": "anxious"
        },
        "subtitle": None
    },

    {
        "shot_id": "EP1_S01_005",
        "scene": "场景1: 业绩压力",
        "duration": 12,
        "h3_prompt": """
Medium two-shot of two Chinese female office workers standing in hallway after meeting,
left: 28-year-old with ponytail looking worried, right: 30-year-old with short hair looking confident,
the confident one leaning in whispering, office corridor background,
natural lighting, casual conversation pose, realistic style
""",
        "camera": "Medium shot, two-shot",
        "audio_bg": "office_corridor_ambience.mp3",
        "dialogue": [
            {
                "character": "李娜",
                "text": "晓婷，你太老实了。现在这行情，光靠正常跑客户哪来得及？",
                "emotion": "persuasive"
            },
            {
                "character": "张晓婷",
                "text": "那……怎么办？",
                "emotion": "confused"
            },
            {
                "character": "李娜",
                "text": "找几个熟人，挂个宽带套餐，过了考核期再退。反正系统查不出来。",
                "emotion": "sly"
            }
        ],
        "voiceover": None,
        "subtitle": None
    },

    # ==================== 场景2: 家庭压力 (0:45-1:30, 3个镜头) ====================

    {
        "shot_id": "EP1_S02_001",
        "scene": "场景2: 家庭压力",
        "duration": 15,
        "h3_prompt": """
Wide shot of modest Chinese apartment living room at night, warm lighting,
布艺沙发, small coffee table, TV on wall, family photos on wall,
28-year-old female just entered the room looking tired,
30-year-old male sitting on sofa looking at phone with worried expression,
warm yellow lighting, cozy but modest atmosphere, realistic style
""",
        "camera": "Wide shot, fixed",
        "audio_bg": "home_ambience_night.mp3",
        "dialogue": [
            {
                "character": "老公",
                "text": "老婆，这个月房贷你交了吗？我这个月跑外卖被投诉，扣了2000块……",
                "emotion": "worried"
            },
            {
                "character": "张晓婷",
                "text": "我知道了，我明天去取钱。",
                "emotion": "tired"
            }
        ],
        "voiceover": None,
        "subtitle": "晚上，张晓婷家中"
    },

    {
        "shot_id": "EP1_S02_002",
        "scene": "场景2: 家庭压力",
        "duration": 12,
        "h3_prompt": """
Medium shot of 65-year-old Chinese elderly woman coming out from bedroom,
gray hair, simple home clothes, kind but tired face, holding medicine bottle,
living room background, warm lighting, realistic detailed elderly face
""",
        "camera": "Medium shot, fixed",
        "audio_bg": "home_ambience_night.mp3",
        "dialogue": {
            "character": "婆婆",
            "text": "晓婷啊，我的降压药快吃完了，下次买药记得带发票报销。",
            "emotion": "gentle"
        },
        "voiceover": None,
        "subtitle": None
    },

    {
        "shot_id": "EP1_S02_003",
        "scene": "场景2: 家庭压力",
        "duration": 18,
        "h3_prompt": """
Close-up of 28-year-old Chinese female looking at herself in bedroom mirror,
tired face with slight dark circles under eyes, ponytail slightly messy,
eyes starting to well up with tears but holding back, exhausted expression,
dim bedroom lighting, mirror reflection showing emotional stress,
realistic detailed face showing vulnerability, 4K quality
""",
        "camera": "Close-up, fixed",
        "audio_bg": "bedroom_quiet_ambience.mp3",
        "dialogue": None,
        "voiceover": {
            "character": "张晓婷",
            "text": "（内心）还差42个宽带，28个套餐……扣了5000块，这个月房贷怎么办？",
            "emotion": "desperate"
        },
        "subtitle": None
    },

    # ==================== 场景3: 代理商的"帮助" (1:30-2:15, 3个镜头) ====================

    {
        "shot_id": "EP1_S03_001",
        "scene": "场景3: 代理商",
        "duration": 15,
        "h3_prompt": """
Medium two-shot of office cubicle, 28-year-old female office worker at desk,
35-year-old male agent in casual business attire standing beside desk,
the male leaning in with friendly but sly expression, whispering,
office background with computers and files, natural office lighting,
realistic style showing casual conversation
""",
        "camera": "Medium shot, two-shot",
        "audio_bg": "office_daytime_ambience.mp3",
        "dialogue": [
            {
                "character": "小王",
                "text": "晓婷姐，听说你这个月业绩有点紧张？",
                "emotion": "friendly"
            },
            {
                "character": "张晓婷",
                "text": "是啊……还差得远呢。",
                "emotion": "worried"
            }
        ],
        "voiceover": None,
        "subtitle": "第二天，代理商小王来找张晓婷"
    },

    {
        "shot_id": "EP1_S03_002",
        "scene": "场景3: 代理商",
        "duration": 18,
        "h3_prompt": """
Close-up of 35-year-old Chinese male agent with sly friendly smile,
short hair, casual business shirt, leaning forward with persuasive expression,
lowering voice gesture with hand near mouth as if sharing secret,
office background blurred, warm lighting on face,
realistic detailed face showing cunning friendliness
""",
        "camera": "Close-up, fixed",
        "audio_bg": "office_daytime_ambience.mp3",
        "dialogue": {
            "character": "小王",
            "text": "我这边有些'资源'，可以帮你冲一冲数据。就是找几个配合户，挂个宽带套餐，过了考核期再退掉。反正系统查不出来，好多人都这么干。",
            "emotion": "persuasive"
        },
        "voiceover": None,
        "subtitle": None
    },

    {
        "shot_id": "EP1_S03_003",
        "scene": "场景3: 代理商",
        "duration": 12,
        "h3_prompt": """
Close-up of 28-year-old Chinese female office worker, ponytail,
alert worried expression, slight frown, eyes showing inner conflict,
office background blurred, natural lighting,
realistic detailed face showing hesitation and moral struggle
""",
        "camera": "Close-up, fixed",
        "audio_bg": "office_daytime_ambience.mp3",
        "dialogue": [
            {
                "character": "张晓婷",
                "text": "这……不合规吧？",
                "emotion": "hesitant"
            },
            {
                "character": "小王",
                "text": "哎呀，大家都这么做！你要是不做，业绩垫底，扣了钱，房贷怎么办？我微信联系你。",
                "emotion": "persuasive"
            }
        ],
        "voiceover": None,
        "subtitle": None
    },

    # ==================== 场景4: 收茶叶 + 结尾 (2:15-3:00, 5个镜头) ====================

    {
        "shot_id": "EP1_S04_001",
        "scene": "场景4: 收茶叶",
        "duration": 12,
        "h3_prompt": """
Medium shot of small neighborhood convenience store interior,
60-year-old Chinese elderly woman店主 behind counter smiling warmly,
holding a gift box of tea, 28-year-old female customer in work clothes,
warm afternoon lighting through shop window, cozy neighborhood store atmosphere,
shelves with products in background, realistic style
""",
        "camera": "Medium shot, fixed",
        "audio_bg": "small_shop_ambience.mp3",
        "dialogue": [
            {
                "character": "刘阿姨",
                "text": "小张，你真是太热心了！每次有问题你都来。这是我女儿从杭州带回来的龙井茶，你拿着。",
                "emotion": "warm"
            },
            {
                "character": "张晓婷",
                "text": "刘阿姨，这怎么好意思……",
                "emotion": "hesitant"
            }
        ],
        "voiceover": None,
        "subtitle": "几天后，张晓婷走访客户"
    },

    {
        "shot_id": "EP1_S04_002",
        "scene": "场景4: 收茶叶",
        "duration": 8,
        "h3_prompt": """
Close-up of hands holding elegant tea gift box,
beautifully packaged with traditional Chinese design,
tea box being passed from elderly hands to young hands,
soft warm lighting, realistic detailed product shot
""",
        "camera": "Close-up, fixed on hands",
        "audio_bg": "small_shop_ambience.mp3",
        "dialogue": {
            "character": "刘阿姨",
            "text": "你帮了我这么多次，就一盒茶叶，不值什么钱！你不拿，我心里过意不去！",
            "emotion": "insistent"
        },
        "voiceover": None,
        "subtitle": None
    },

    {
        "shot_id": "EP1_S04_003",
        "scene": "场景4: 收茶叶",
        "duration": 6,
        "h3_prompt": """
Close-up of 28-year-old Chinese female face, ponytail,
hesitant expression slowly changing to acceptance, slight smile,
eyes showing inner rationalization, warm lighting on face,
realistic detailed emotional transition
""",
        "camera": "Close-up, fixed",
        "audio_bg": "small_shop_ambience.mp3",
        "dialogue": {
            "character": "张晓婷",
            "text": "那……谢谢刘阿姨了。",
            "emotion": "resigned"
        },
        "voiceover": {
            "character": "张晓婷",
            "text": "（内心）就一盒茶叶……应该不算什么吧？",
            "emotion": "self-convincing"
        },
        "subtitle": None
    },

    {
        "shot_id": "EP1_S04_004",
        "scene": "场景4: 结尾",
        "duration": 12,
        "h3_prompt": """
Wide shot of dark bedroom at night, 28-year-old Chinese female lying in bed,
eyes open staring at ceiling, unable to sleep, husband sleeping beside her,
dim moonlight through curtains creating shadows, quiet night atmosphere,
showing insomnia and inner turmoil, realistic night scene
""",
        "camera": "Wide shot, high angle",
        "audio_bg": "night_bedroom_quiet.mp3",
        "dialogue": None,
        "voiceover": {
            "character": "张晓婷",
            "text": "（内心独白）片区经理的批评……老公说扣了2000块……婆婆说降压药快吃完了……小王说大家都这么干……",
            "emotion": "anxious"
        },
        "subtitle": "晚上，张晓婷躺在床上，翻来覆去睡不着"
    },

    {
        "shot_id": "EP1_S04_005",
        "scene": "场景4: 结尾",
        "duration": 8,
        "h3_prompt": """
Extreme close-up of 28-year-old Chinese female face in darkness,
eyes open, inner struggle visible in expression,
dramatic side lighting creating shadows on face,
slow camera push in to eyes showing moral conflict,
realistic detailed face, cinematic style, 4K quality
""",
        "camera": "Extreme close-up, slow push in",
        "audio_bg": "heartbeat_sound_subtle.mp3",
        "dialogue": None,
        "voiceover": [
            {
                "character": "张晓婷",
                "text": "就挂几个……应该没事吧？反正过了考核期就退……大家都这么做……就这一次……",
                "emotion": "self-convincing"
            },
            {
                "character": "旁白",
                "text": "业绩压力，生活压力，同事的'经验'，代理商的'帮助'……陷阱，就这样一点点张开。",
                "emotion": "serious"
            }
        ],
        "subtitle": "【第二集预告】第二集《诱惑》敬请期待"
    }
]

# 统计信息
EPISODE1_STATS = {
    "total_duration": 180,  # 3分钟 = 180秒
    "total_shots": 15,
    "scene_count": 4,
    "dialogue_count": 20,
    "voiceover_count": 8
}

if __name__ == "__main__":
    print("=" * 60)
    print("《冲刺的代价》第一集《压力》分镜脚本")
    print("=" * 60)
    print(f"总时长: {EPISODE1_STATS['total_duration']}秒 (3分钟)")
    print(f"镜头数: {EPISODE1_STATS['total_shots']}个")
    print(f"场景数: {EPISODE1_STATS['scene_count']}个")
    print(f"对话数: {EPISODE1_STATS['dialogue_count']}段")
    print(f"旁白数: {EPISODE1_STATS['voiceover_count']}段")
    print("=" * 60)

    for idx, shot in enumerate(EPISODE1_SHOTS, 1):
        print(f"\n镜头 {idx}: {shot['shot_id']}")
        print(f"  场景: {shot['scene']}")
        print(f"  时长: {shot['duration']}秒")
        print(f"  机位: {shot['camera']}")
        if shot['dialogue']:
            if isinstance(shot['dialogue'], list):
                print(f"  对话: {len(shot['dialogue'])}段")
            else:
                print(f"  对话: 1段")
        if shot['voiceover']:
            print(f"  旁白: 有")

    print("\n" + "=" * 60)
    print("分镜脚本编写完成！")
    print("=" * 60)
