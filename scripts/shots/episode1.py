"""
第一集《压力》分镜数据
总时长：5分钟
场景数：8个
镜头数：27个
选择点：2个
"""

episode1_shots = {
    "episode": 1,
    "title": "压力",
    "duration": 300,  # 秒
    "scenes": [
        {
            "scene_id": "S01",
            "scene_name": "市公司周例会",
            "location": "会议室",
            "time": "上午9:00",
            "duration": 90,
            "shots": [
                {
                    "shot_id": "EP1_S01_001",
                    "duration": 10,
                    "shot_type": "wide_shot",
                    "camera_movement": "dolly_in_slow",
                    "h3_prompt": "Modern conference room, U-shaped desk, large screen showing performance rankings with '东区 78% ↓12%' highlighted in red, seven managers sitting seriously around table, cold blue lighting, professional corporate atmosphere, realistic style, 4K quality",
                    "audio": {
                        "background": "office_ambience.mp3",
                        "sfx": ["mouse_click", "screen_beep"],
                        "voiceover": None
                    },
                    "subtitles": []
                },
                {
                    "shot_id": "EP1_S01_002",
                    "duration": 5,
                    "shot_type": "close_up",
                    "camera_movement": "static",
                    "h3_prompt": "Close-up of large screen displaying performance ranking table, '东区 78%' in red highlight, professional presentation style",
                    "audio": {
                        "background": "office_ambience.mp3",
                        "sfx": ["mouse_click"],
                        "voiceover": None
                    },
                    "subtitles": []
                },
                {
                    "shot_id": "EP1_S01_003",
                    "duration": 20,
                    "shot_type": "medium_shot",
                    "camera_movement": "static",
                    "h3_prompt": "55-year-old Chinese male CEO in dark suit, white hair, stern angry expression, sitting at head of conference table, pointing at screen, serious corporate atmosphere, realistic business portrait",
                    "audio": {
                        "background": "office_ambience.mp3",
                        "dialogue": {
                            "character": "市公司总经理",
                            "text": "东区林峰！你这个排名怎么回事？连续三个季度垫底！78%的完成率，同比还下降12%！你们东区是不是不想干了？",
                            "voice_id": "male_authoritative_001",
                            "emotion": "angry",
                            "speed": 0.9,
                            "pitch": -2
                        }
                    },
                    "subtitles": ["东区林峰！", "你这个排名怎么回事？", "连续三个季度垫底！"]
                },
                {
                    "shot_id": "EP1_S01_004",
                    "duration": 10,
                    "shot_type": "close_up",
                    "camera_movement": "static",
                    "h3_prompt": "38-year-old Chinese male manager in white shirt, nervous expression, sweat on forehead, looking down, tense posture, office environment, realistic portrait, anxious mood",
                    "audio": {
                        "background": "office_ambience.mp3",
                        "sfx": ["heartbeat_sound"],
                        "voiceover": None
                    },
                    "subtitles": []
                },
                {
                    "shot_id": "EP1_S01_005",
                    "duration": 5,
                    "shot_type": "insert",
                    "camera_movement": "static",
                    "h3_prompt": "Close-up of clenched fist under conference table, knuckles white from tension, realistic detail",
                    "audio": {
                        "background": "office_ambience.mp3",
                        "sfx": ["heartbeat_sound_stronger"],
                        "voiceover": None
                    },
                    "subtitles": []
                },
                {
                    "shot_id": "EP1_S01_006",
                    "duration": 5,
                    "shot_type": "cutaway",
                    "camera_movement": "pan_left",
                    "h3_prompt": "Other managers at conference table, some whispering, some looking at phones, some smirking, realistic business meeting atmosphere",
                    "audio": {
                        "background": "office_ambience.mp3",
                        "sfx": ["whisper_sound"],
                        "voiceover": None
                    },
                    "subtitles": []
                },
                {
                    "shot_id": "EP1_S01_007",
                    "duration": 15,
                    "shot_type": "medium_shot",
                    "camera_movement": "static",
                    "h3_prompt": "CEO at conference table, serious but slightly softer expression, making final remarks, realistic business portrait",
                    "audio": {
                        "background": "office_ambience.mp3",
                        "dialogue": {
                            "character": "市公司总经理",
                            "text": "各位，四季度是全年的关键期。省公司已经下了死命令，完不成任务的单位，一把手就地免职。我不希望在座的各位年底离开这个会议室。散会！",
                            "voice_id": "male_authoritative_001",
                            "emotion": "serious",
                            "speed": 0.85,
                            "pitch": -2
                        }
                    },
                    "subtitles": ["四季度是全年的关键期", "完不成任务的单位，一把手就地免职", "散会！"]
                },
                {
                    "shot_id": "EP1_S01_008",
                    "duration": 10,
                    "shot_type": "wide_shot",
                    "camera_movement": "static",
                    "h3_prompt": "Conference room hallway, managers leaving meeting room, Lin Feng walking last with tired expression, others whispering ahead, cold office lighting",
                    "audio": {
                        "background": "office_ambience.mp3",
                        "sfx": ["footsteps", "door_closing"],
                        "dialogue": {
                            "character": "经理A",
                            "text": "林峰这次怕是保不住了",
                            "voice_id": "male_neutral_001",
                            "emotion": "gossip",
                            "speed": 1.0,
                            "pitch": 0,
                            "volume": 0.6
                        }
                    },
                    "subtitles": ["(窃窃私语) 林峰这次怕是保不住了..."]
                },
                {
                    "shot_id": "EP1_S01_009",
                    "duration": 5,
                    "shot_type": "close_up",
                    "camera_movement": "static",
                    "h3_prompt": "Inside elevator, Lin Feng standing alone, reflection in glass door showing tired and worried expression, dim lighting",
                    "audio": {
                        "background": "elevator_ambience.mp3",
                        "sfx": ["elevator_beep"],
                        "voiceover": None
                    },
                    "subtitles": [],
                    "overlay_text": "距离年底考核，还有87天"
                }
            ]
        },
        {
            "scene_id": "S02",
            "scene_name": "林峰办公室",
            "location": "办公室",
            "time": "下午14:00",
            "duration": 60,
            "shots": [
                {
                    "shot_id": "EP1_S02_001",
                    "duration": 5,
                    "shot_type": "wide_shot",
                    "camera_movement": "static",
                    "h3_prompt": "Medium-sized office, wooden desk covered with documents and customer files, Lin Feng sitting at desk looking at laptop, bookshelf behind, window showing city view, neutral office lighting, realistic style",
                    "audio": {
                        "background": "office_quiet.mp3",
                        "sfx": [],
                        "voiceover": None
                    },
                    "subtitles": []
                },
                {
                    "shot_id": "EP1_S02_002",
                    "duration": 10,
                    "shot_type": "insert",
                    "camera_movement": "static",
                    "h3_prompt": "Close-up of laptop screen showing Excel spreadsheet with customer list, '华通科技 500万' circled in red pen, '总缺口：800万' at bottom, realistic screen detail",
                    "audio": {
                        "background": "office_quiet.mp3",
                        "sfx": ["pen_writing"],
                        "voiceover": None
                    },
                    "subtitles": []
                },
                {
                    "shot_id": "EP1_S02_003",
                    "duration": 15,
                    "shot_type": "close_up",
                    "camera_movement": "static",
                    "h3_prompt": "Lin Feng rubbing temples with both hands, eyes closed, exhausted expression, looking at window, contemplative mood, realistic portrait",
                    "audio": {
                        "background": "office_quiet.mp3",
                        "voiceover": {
                            "character": "林峰",
                            "text": "800万的缺口，还有80天。华通科技这个单子如果能拿下，问题就解决了一大半。但孙总那个人……不好对付。",
                            "voice_id": "male_calm_001",
                            "emotion": "worried",
                            "speed": 0.9,
                            "pitch": 0
                        }
                    },
                    "subtitles": ["(内心独白)", "800万的缺口，还有80天", "华通科技这个单子如果能拿下..."]
                },
                {
                    "shot_id": "EP1_S02_004",
                    "duration": 10,
                    "shot_type": "insert",
                    "camera_movement": "static",
                    "h3_prompt": "Mobile phone on desk vibrating and ringing, screen showing '老婆' contact name calling, realistic phone detail",
                    "audio": {
                        "background": "office_quiet.mp3",
                        "sfx": ["phone_ring"],
                        "voiceover": None
                    },
                    "subtitles": []
                },
                {
                    "shot_id": "EP1_S02_005",
                    "duration": 20,
                    "shot_type": "split_screen",
                    "camera_movement": "static",
                    "h3_prompt": "Split screen: Left - Lin Feng in office holding phone to ear, tired expression; Right - Su Qing at home in living room, warm home environment, gentle expression, realistic dual scene",
                    "audio": {
                        "background": "office_quiet.mp3 + home_ambience.mp3",
                        "dialogue": [
                            {
                                "character": "苏晴",
                                "text": "老公，今天开家长会，老师说小雨的钢琴弹得特别好，可以报那个市里的钢琴兴趣班。但学费有点贵，一年2万块。你看……",
                                "voice_id": "female_gentle_001",
                                "emotion": "caring",
                                "speed": 0.95,
                                "pitch": 2
                            },
                            {
                                "character": "林峰",
                                "text": "我知道了，回头再说。",
                                "voice_id": "male_calm_001",
                                "emotion": "tired",
                                "speed": 0.9,
                                "pitch": 0
                            },
                            {
                                "character": "苏晴",
                                "text": "你怎么了？声音听起来不太好。",
                                "voice_id": "female_gentle_001",
                                "emotion": "concerned",
                                "speed": 0.95,
                                "pitch": 2
                            },
                            {
                                "character": "林峰",
                                "text": "没事，就是有点累。晚上回去再聊。",
                                "voice_id": "male_calm_001",
                                "emotion": "tired",
                                "speed": 0.9,
                                "pitch": 0
                            }
                        ]
                    },
                    "subtitles": ["老师说小雨可以报钢琴班", "学费一年2万块", "我知道了，回头再说"]
                }
            ]
        },
        {
            "scene_id": "S03",
            "scene_name": "老赵游说",
            "location": "办公室",
            "time": "下午14:30",
            "duration": 60,
            "shots": [
                {
                    "shot_id": "EP1_S03_001",
                    "duration": 10,
                    "shot_type": "medium_shot",
                    "camera_movement": "static",
                    "h3_prompt": "40-year-old Chinese male manager in light blue shirt, holding thermos cup, friendly but cunning smile, pushing office door open, realistic business portrait",
                    "audio": {
                        "background": "office_quiet.mp3",
                        "sfx": ["door_knock", "door_open"],
                        "dialogue": {
                            "character": "老赵",
                            "text": "老林，在忙呢？",
                            "voice_id": "male_energetic_001",
                            "emotion": "friendly",
                            "speed": 1.1,
                            "pitch": 1
                        }
                    },
                    "subtitles": ["老赵：老林，在忙呢？"]
                },
                {
                    "shot_id": "EP1_S03_002",
                    "duration": 30,
                    "shot_type": "two_shot",
                    "camera_movement": "static",
                    "h3_prompt": "Two managers sitting across desk, Zhao leaning forward conspiratorially, Lin Feng looking hesitant, office environment, realistic business meeting",
                    "audio": {
                        "background": "office_quiet.mp3",
                        "dialogue": [
                            {
                                "character": "老赵",
                                "text": "老林，上午的会你也看到了。总经理这次是动真格的。你那个业绩缺口，打算怎么补？",
                                "voice_id": "male_energetic_001",
                                "emotion": "conspiratorial",
                                "speed": 1.0,
                                "pitch": 1
                            },
                            {
                                "character": "林峰",
                                "text": "还能怎么办？硬着头皮往前冲呗。华通科技那个孙总，我准备这两天去拜访。",
                                "voice_id": "male_calm_001",
                                "emotion": "helpless",
                                "speed": 0.95,
                                "pitch": 0
                            },
                            {
                                "character": "老赵",
                                "text": "孙总啊……我跟你说个实话。孙总那个单子，你要真想拿下，得'意思意思'。我上季度那个德信实业300万的单子，就是这么搞定的。你懂的。",
                                "voice_id": "male_energetic_001",
                                "emotion": "suggestive",
                                "speed": 1.0,
                                "pitch": 1
                            }
                        ]
                    },
                    "subtitles": ["你那个业绩缺口，打算怎么补？", "孙总那个单子，得'意思意思'", "你懂的"]
                },
                {
                    "shot_id": "EP1_S03_003",
                    "duration": 15,
                    "shot_type": "close_up",
                    "camera_movement": "static",
                    "h3_prompt": "Lin Feng's face, conflicted expression, frowning, hesitant, realistic emotional portrait",
                    "audio": {
                        "background": "office_quiet.mp3",
                        "dialogue": [
                            {
                                "character": "林峰",
                                "text": "这……不合规吧？",
                                "voice_id": "male_calm_001",
                                "emotion": "worried",
                                "speed": 0.9,
                                "pitch": 0
                            },
                            {
                                "character": "老赵",
                                "text": "我教你个窍门，你可别告诉别人……我上个月就是这么把数据做上去的。你要是死守规矩，就等着垫底吧。反正我话放这了，你自己想想。我走了。",
                                "voice_id": "male_energetic_001",
                                "emotion": "dismissive",
                                "speed": 1.1,
                                "pitch": 1
                            }
                        ]
                    },
                    "subtitles": ["这……不合规吧？", "我教你个窍门，别告诉别人", "你要是死守规矩，就等着垫底"]
                },
                {
                    "shot_id": "EP1_S03_004",
                    "duration": 5,
                    "shot_type": "wide_shot",
                    "camera_movement": "static",
                    "h3_prompt": "Zhao standing up and leaving office, closing door behind, Lin Feng sitting alone at desk",
                    "audio": {
                        "background": "office_quiet.mp3",
                        "sfx": ["door_close"],
                        "voiceover": None
                    },
                    "subtitles": []
                }
            ]
        },
        # 继续添加其他场景...
    ],
    "choice_points": [
        {
            "choice_id": "CP1_1",
            "trigger_time": 210,  # 3:30
            "scene_id": "S03",
            "after_shot": "EP1_S03_004",
            "context": "林峰看着孙总的名片，陷入沉思……",
            "question": "你会怎么做？",
            "options": [
                {
                    "option_id": "A",
                    "type": "green",
                    "text": "守住底线",
                    "detail": "不行，我不能走这条路。我去找孙总，用专业和服务打动他。",
                    "effects": {
                        "integrity_change": 5,
                        "flags": [],
                        "next_branch": "EP1_CP1_A"
                    }
                },
                {
                    "option_id": "B",
                    "type": "yellow",
                    "text": "试探一下",
                    "detail": "要不……先约孙总吃个饭，试探试探？就是吃个饭，应该没什么吧。",
                    "effects": {
                        "integrity_change": -3,
                        "flags": ["围猎接触"],
                        "next_branch": "EP1_CP1_B"
                    }
                },
                {
                    "option_id": "C",
                    "type": "orange",
                    "text": "另寻他路",
                    "detail": "我先不找孙总，看看其他客户有没有机会。但时间真的不多了……",
                    "effects": {
                        "integrity_change": 2,
                        "flags": ["压力累积"],
                        "next_branch": "EP1_CP1_C"
                    }
                }
            ],
            "countdown": 30
        },
        {
            "choice_id": "CP1_2",
            "trigger_time": 290,  # 4:50
            "scene_id": "S05",
            "context": "老赵发来微信：'可以互相帮忙刷数据，你参与吗？'，此时纪检组刚刚发布作风检查通知……",
            "question": "你会怎么选？",
            "options": [
                {
                    "option_id": "A",
                    "type": "green",
                    "text": "坚决拒绝",
                    "detail": "这是弄虚作假，我不能干。立即回复'不参与'并截图保存。",
                    "effects": {
                        "integrity_change": 8,
                        "flags": [],
                        "next_branch": "EP1_CP2_A"
                    }
                },
                {
                    "option_id": "B",
                    "type": "yellow",
                    "text": "犹豫观望",
                    "detail": "'我再想想……' 不回复，也不明确拒绝。",
                    "effects": {
                        "integrity_change": -2,
                        "flags": ["造假犹豫"],
                        "next_branch": "EP1_CP2_B"
                    }
                },
                {
                    "option_id": "C",
                    "type": "red",
                    "text": "参与造假",
                    "detail": "'行，怎么操作？' 回复老赵，准备参与数据造假。",
                    "effects": {
                        "integrity_change": -10,
                        "flags": ["造假标志"],
                        "next_branch": "EP1_CP2_C"
                    }
                }
            ],
            "countdown": 30
        }
    ]
}
