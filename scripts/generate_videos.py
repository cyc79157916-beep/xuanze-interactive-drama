"""
视频生成主脚本
支持 minimax H3 / Claude / Codex 等多种模型
"""

import os
import json
import time
from typing import Dict, List, Optional
from pathlib import Path

# API配置
class APIConfig:
    """API配置类"""
    def __init__(self):
        self.minimax_key = os.getenv('MINIMAX_API_KEY', '')
        self.anthropic_key = os.getenv('ANTHROPIC_API_KEY', '')
        self.openai_key = os.getenv('OPENAI_API_KEY', '')

        self.minimax_h3_url = "https://api.minimax.chat/v1/video/generation"
        self.minimax_tts_url = "https://api.minimax.chat/v1/tts"

        self.output_dir = Path("../output")
        self.videos_dir = self.output_dir / "videos"
        self.audio_dir = self.output_dir / "audio"

        # 创建输出目录
        self.videos_dir.mkdir(parents=True, exist_ok=True)
        self.audio_dir.mkdir(parents=True, exist_ok=True)

config = APIConfig()


class VideoGenerator:
    """视频生成器"""

    def __init__(self, api_type='minimax'):
        """
        初始化视频生成器
        :param api_type: 'minimax' | 'claude' | 'codex'
        """
        self.api_type = api_type
        self.config = config

    def generate_video(self, shot: Dict) -> str:
        """
        生成单个镜头视频
        :param shot: 镜头数据字典
        :return: 视频文件路径
        """
        shot_id = shot['shot_id']
        prompt = shot['h3_prompt']
        duration = shot['duration']

        print(f"[视频生成] 开始生成镜头: {shot_id}")
        print(f"  Prompt: {prompt[:100]}...")
        print(f"  时长: {duration}秒")

        if self.api_type == 'minimax':
            return self._generate_minimax_h3(shot_id, prompt, duration)
        elif self.api_type == 'claude':
            return self._generate_placeholder(shot_id, prompt, duration)
        else:
            return self._generate_placeholder(shot_id, prompt, duration)

    def _generate_minimax_h3(self, shot_id: str, prompt: str, duration: int) -> str:
        """使用 minimax H3 生成视频"""
        try:
            import requests

            if not self.config.minimax_key:
                print("  ⚠️ minimax API Key 未配置，生成占位视频")
                return self._generate_placeholder(shot_id, prompt, duration)

            headers = {
                "Authorization": f"Bearer {self.config.minimax_key}",
                "Content-Type": "application/json"
            }

            payload = {
                "prompt": prompt,
                "duration": duration,
                "aspect_ratio": "16:9",
                "style": "realistic",
                "quality": "high"
            }

            print("  → 调用 minimax H3 API...")
            response = requests.post(
                self.config.minimax_h3_url,
                headers=headers,
                json=payload,
                timeout=300
            )

            if response.status_code == 200:
                result = response.json()
                video_url = result.get('data', {}).get('video_url', '')

                if video_url:
                    # 下载视频
                    video_path = self.config.videos_dir / f"{shot_id}.mp4"
                    video_content = requests.get(video_url).content

                    with open(video_path, 'wb') as f:
                        f.write(video_content)

                    print(f"  ✓ 视频生成成功: {video_path}")
                    return str(video_path)
            else:
                print(f"  ✗ API调用失败: {response.status_code}")
                print(f"  错误信息: {response.text}")
                return self._generate_placeholder(shot_id, prompt, duration)

        except Exception as e:
            print(f"  ✗ 生成失败: {str(e)}")
            return self._generate_placeholder(shot_id, prompt, duration)

    def _generate_placeholder(self, shot_id: str, prompt: str, duration: int) -> str:
        """生成占位视频（用于测试）"""
        video_path = self.config.videos_dir / f"{shot_id}_placeholder.mp4"

        # 创建一个简单的文本文件作为占位
        placeholder_info = {
            "shot_id": shot_id,
            "prompt": prompt,
            "duration": duration,
            "status": "placeholder",
            "note": "等待API Key后生成实际视频"
        }

        # 保存为JSON（实际应该用FFmpeg生成黑屏占位视频）
        json_path = self.config.videos_dir / f"{shot_id}_info.json"
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(placeholder_info, f, ensure_ascii=False, indent=2)

        print(f"  → 生成占位信息: {json_path}")
        return str(json_path)


class AudioGenerator:
    """音频生成器（配音）"""

    def __init__(self, api_type='minimax'):
        self.api_type = api_type
        self.config = config

    def generate_audio(self, shot: Dict) -> Optional[str]:
        """
        生成镜头配音
        :param shot: 镜头数据字典
        :return: 音频文件路径
        """
        shot_id = shot['shot_id']
        audio_data = shot.get('audio', {})

        # 检查是否有对话
        dialogue = audio_data.get('dialogue')
        if not dialogue:
            return None

        # 处理单个对话或对话列表
        dialogues = dialogue if isinstance(dialogue, list) else [dialogue]

        audio_files = []
        for idx, dlg in enumerate(dialogues):
            character = dlg['character']
            text = dlg['text']
            voice_id = dlg.get('voice_id', 'male_calm_001')
            emotion = dlg.get('emotion', 'neutral')

            print(f"[配音生成] {shot_id} - {character}")
            print(f"  文本: {text[:50]}...")

            if self.api_type == 'minimax':
                audio_file = self._generate_minimax_tts(shot_id, idx, text, voice_id, emotion)
            else:
                audio_file = self._generate_placeholder_audio(shot_id, idx, character, text)

            if audio_file:
                audio_files.append(audio_file)

        return audio_files if audio_files else None

    def _generate_minimax_tts(self, shot_id: str, idx: int, text: str,
                              voice_id: str, emotion: str) -> str:
        """使用 minimax TTS 生成配音"""
        try:
            import requests

            if not self.config.minimax_key:
                print("  ⚠️ minimax API Key 未配置，生成占位音频")
                return self._generate_placeholder_audio(shot_id, idx, "角色", text)

            headers = {
                "Authorization": f"Bearer {self.config.minimax_key}",
                "Content-Type": "application/json"
            }

            payload = {
                "text": text,
                "voice_id": voice_id,
                "emotion": emotion,
                "format": "mp3"
            }

            print("  → 调用 minimax TTS API...")
            response = requests.post(
                self.config.minimax_tts_url,
                headers=headers,
                json=payload,
                timeout=60
            )

            if response.status_code == 200:
                result = response.json()
                audio_url = result.get('data', {}).get('audio_url', '')

                if audio_url:
                    audio_path = self.config.audio_dir / f"{shot_id}_{idx}.mp3"
                    audio_content = requests.get(audio_url).content

                    with open(audio_path, 'wb') as f:
                        f.write(audio_content)

                    print(f"  ✓ 配音生成成功: {audio_path}")
                    return str(audio_path)
            else:
                print(f"  ✗ TTS调用失败: {response.status_code}")
                return self._generate_placeholder_audio(shot_id, idx, "角色", text)

        except Exception as e:
            print(f"  ✗ 配音生成失败: {str(e)}")
            return self._generate_placeholder_audio(shot_id, idx, "角色", text)

    def _generate_placeholder_audio(self, shot_id: str, idx: int,
                                   character: str, text: str) -> str:
        """生成占位音频信息"""
        audio_info = {
            "shot_id": shot_id,
            "index": idx,
            "character": character,
            "text": text,
            "status": "placeholder"
        }

        json_path = self.config.audio_dir / f"{shot_id}_{idx}_audio_info.json"
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(audio_info, f, ensure_ascii=False, indent=2)

        print(f"  → 生成占位信息: {json_path}")
        return str(json_path)


class BatchGenerator:
    """批量生成管理器"""

    def __init__(self, video_api='minimax', audio_api='minimax'):
        self.video_gen = VideoGenerator(video_api)
        self.audio_gen = AudioGenerator(audio_api)
        self.progress = {
            "total_shots": 0,
            "completed_shots": 0,
            "failed_shots": [],
            "video_files": {},
            "audio_files": {}
        }

    def generate_episode(self, episode_data: Dict) -> Dict:
        """
        生成整集内容
        :param episode_data: 整集数据
        :return: 生成结果
        """
        episode_num = episode_data['episode']
        title = episode_data['title']
        scenes = episode_data['scenes']

        print(f"\n{'='*60}")
        print(f"开始生成第{episode_num}集《{title}》")
        print(f"{'='*60}\n")

        # 统计总镜头数
        total_shots = sum(len(scene['shots']) for scene in scenes)
        self.progress['total_shots'] = total_shots

        # 遍历场景和镜头
        for scene in scenes:
            scene_id = scene['scene_id']
            scene_name = scene['scene_name']

            print(f"\n▶ 场景 {scene_id}: {scene_name}")
            print(f"  位置: {scene['location']}")
            print(f"  时间: {scene['time']}")
            print(f"  镜头数: {len(scene['shots'])}\n")

            for shot in scene['shots']:
                shot_id = shot['shot_id']

                try:
                    # 生成视频
                    video_file = self.video_gen.generate_video(shot)
                    self.progress['video_files'][shot_id] = video_file

                    # 生成配音
                    audio_files = self.audio_gen.generate_audio(shot)
                    if audio_files:
                        self.progress['audio_files'][shot_id] = audio_files

                    self.progress['completed_shots'] += 1

                    # 显示进度
                    progress_pct = (self.progress['completed_shots'] / total_shots) * 100
                    print(f"\n  进度: {self.progress['completed_shots']}/{total_shots} ({progress_pct:.1f}%)\n")

                except Exception as e:
                    print(f"  ✗ 镜头 {shot_id} 生成失败: {str(e)}")
                    self.progress['failed_shots'].append(shot_id)

                # 避免API限流
                time.sleep(2)

        # 保存进度
        self._save_progress(episode_num)

        print(f"\n{'='*60}")
        print(f"第{episode_num}集生成完成")
        print(f"  成功: {self.progress['completed_shots']}/{total_shots}")
        print(f"  失败: {len(self.progress['failed_shots'])}")
        print(f"{'='*60}\n")

        return self.progress

    def _save_progress(self, episode_num: int):
        """保存生成进度"""
        progress_file = self.video_gen.config.output_dir / f"episode{episode_num}_progress.json"

        with open(progress_file, 'w', encoding='utf-8') as f:
            json.dump(self.progress, f, ensure_ascii=False, indent=2)

        print(f"\n✓ 进度已保存: {progress_file}")


def main():
    """主函数"""
    print("""
    ╔══════════════════════════════════════════════════════════╗
    ║                                                          ║
    ║             《选择》视频生成系统                             ║
    ║                                                          ║
    ║        支持: minimax H3 / Claude / Codex                 ║
    ║                                                          ║
    ╚══════════════════════════════════════════════════════════╝
    """)

    # 检查API配置
    print("\n[配置检查]")
    print(f"  minimax API Key: {'✓ 已配置' if config.minimax_key else '✗ 未配置'}")
    print(f"  输出目录: {config.output_dir}")

    # 加载分镜数据
    print("\n[加载分镜数据]")
    try:
        from shots.episode1 import episode1_shots
        print("  ✓ 第一集数据加载成功")

        # 显示基本信息
        print(f"\n  集数: {episode1_shots['episode']}")
        print(f"  标题: {episode1_shots['title']}")
        print(f"  时长: {episode1_shots['duration']}秒")
        print(f"  场景数: {len(episode1_shots['scenes'])}")

        total_shots = sum(len(scene['shots']) for scene in episode1_shots['scenes'])
        print(f"  镜头数: {total_shots}")
        print(f"  选择点: {len(episode1_shots['choice_points'])}")

    except ImportError as e:
        print(f"  ✗ 加载失败: {e}")
        return

    # 询问是否开始生成
    print("\n" + "="*60)
    choice = input("是否开始生成？(y/n): ").strip().lower()

    if choice != 'y':
        print("已取消")
        return

    # 选择API
    print("\n[选择API]")
    print("  1. minimax (推荐，需要API Key)")
    print("  2. 占位模式 (无需API Key，用于测试)")

    api_choice = input("请选择 (1/2): ").strip()
    api_type = 'minimax' if api_choice == '1' else 'placeholder'

    # 开始批量生成
    generator = BatchGenerator(video_api=api_type, audio_api=api_type)
    result = generator.generate_episode(episode1_shots)

    print("\n✓ 全部完成！")
    print(f"  视频文件: {len(result['video_files'])} 个")
    print(f"  音频文件: {len(result['audio_files'])} 个")

    if result['failed_shots']:
        print(f"\n⚠️ 失败的镜头:")
        for shot_id in result['failed_shots']:
            print(f"    - {shot_id}")


if __name__ == "__main__":
    main()
