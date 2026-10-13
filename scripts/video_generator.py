#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MiniMax H3 视频生成器
配套 .claude/skills/video-generation.md skill使用
"""

import os
import time
import json
import requests
from pathlib import Path
from typing import Optional, Dict, List
from dotenv import load_dotenv

# 加载环境变量
env_path = Path(__file__).parent / "config" / ".env"
load_dotenv(env_path)

# API配置
API_KEY = os.getenv("MINIMAX_API_KEY")
BASE_URL = "https://api.minimaxi.com"
CREATE_ENDPOINT = f"{BASE_URL}/v2/video_generation"
QUERY_ENDPOINT = f"{BASE_URL}/v2/query/video_generation"

# 输出目录
OUTPUT_DIR = Path(__file__).parent.parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)


class VideoGenerator:
    """MiniMax H3 视频生成器"""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or API_KEY
        if not self.api_key:
            raise ValueError("未找到API Key，请设置MINIMAX_API_KEY环境变量")

        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    def create_task(self,
                   prompt: str,
                   duration: int = 5,
                   resolution: str = "768P",
                   ratio: str = "16:9") -> str:
        """
        创建视频生成任务

        Args:
            prompt: 场景描述
            duration: 视频时长（秒）
            resolution: 分辨率 (480P/768P/2K)
            ratio: 宽高比 (16:9/4:3/1:1/3:4/9:16/21:9/adaptive)

        Returns:
            task_id: 任务ID
        """
        payload = {
            "content": [{"type": "text", "text": prompt}],
            "duration": duration,
            "resolution": resolution,
            "ratio": ratio
        }

        print(f"📤 创建视频任务...")
        print(f"   Prompt: {prompt[:50]}...")
        print(f"   参数: {duration}秒, {resolution}, {ratio}")

        response = requests.post(
            CREATE_ENDPOINT,
            headers=self.headers,
            json=payload,
            timeout=30
        )

        if response.status_code != 200:
            raise Exception(f"创建任务失败: {response.status_code} - {response.text}")

        data = response.json()
        task_id = data.get("task_id")

        if not task_id:
            raise Exception(f"响应中未找到task_id: {data}")

        print(f"✅ 任务创建成功: {task_id}")
        return task_id

    def query_status(self, task_id: str) -> Dict:
        """
        查询任务状态

        Args:
            task_id: 任务ID

        Returns:
            task_info: 任务信息
        """
        url = f"{QUERY_ENDPOINT}?task_id={task_id}"

        response = requests.get(url, headers=self.headers, timeout=30)

        if response.status_code != 200:
            raise Exception(f"查询失败: {response.status_code} - {response.text}")

        data = response.json()
        items = data.get("items", [])

        if not items:
            return {"status": None, "task_id": task_id}

        # 找到对应的任务
        for item in items:
            if item.get("task_id") == task_id:
                return item

        return {"status": None, "task_id": task_id}

    def wait_for_completion(self,
                           task_id: str,
                           max_wait: int = 600,
                           check_interval: int = 10) -> Dict:
        """
        等待任务完成

        Args:
            task_id: 任务ID
            max_wait: 最大等待时间（秒）
            check_interval: 检查间隔（秒）

        Returns:
            task_info: 完成后的任务信息
        """
        print(f"⏳ 等待视频生成...")
        start_time = time.time()

        while time.time() - start_time < max_wait:
            task_info = self.query_status(task_id)
            status = task_info.get("status")

            elapsed = int(time.time() - start_time)
            print(f"   [{elapsed}s] 状态: {status or '处理中...'}")

            if status == "succeeded":
                print(f"✅ 视频生成完成！")
                return task_info
            elif status == "failed":
                error = task_info.get("error", "未知错误")
                raise Exception(f"视频生成失败: {error}")

            time.sleep(check_interval)

        raise TimeoutError(f"等待超时（{max_wait}秒），任务可能仍在处理中")

    def download_video(self, url: str, save_path: Path) -> Path:
        """
        下载视频

        Args:
            url: 视频URL
            save_path: 保存路径

        Returns:
            save_path: 保存的文件路径
        """
        print(f"📥 下载视频...")

        response = requests.get(url, stream=True, timeout=60)
        response.raise_for_status()

        save_path.parent.mkdir(parents=True, exist_ok=True)

        with open(save_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)

        size_mb = save_path.stat().st_size / (1024 * 1024)
        print(f"✅ 视频已保存: {save_path.name} ({size_mb:.2f}MB)")

        return save_path

    def generate(self,
                prompt: str,
                scene_name: str,
                duration: int = 5,
                resolution: str = "768P",
                ratio: str = "16:9",
                output_dir: Optional[Path] = None) -> Path:
        """
        一键生成视频（完整流程）

        Args:
            prompt: 场景描述
            scene_name: 场景名称（用于文件命名）
            duration: 视频时长（秒）
            resolution: 分辨率
            ratio: 宽高比
            output_dir: 输出目录（默认使用OUTPUT_DIR）

        Returns:
            video_path: 生成的视频路径
        """
        # 创建任务
        task_id = self.create_task(prompt, duration, resolution, ratio)

        # 等待完成
        task_info = self.wait_for_completion(task_id)

        # 获取下载URL
        video_url = task_info.get("task_info", {}).get("content", {}).get("url")
        if not video_url:
            raise Exception(f"响应中未找到视频URL: {task_info}")

        # 下载视频
        output_path = (output_dir or OUTPUT_DIR) / f"{scene_name}.mp4"
        return self.download_video(video_url, output_path)

    def batch_generate(self,
                      shots: List[Dict],
                      output_dir: Optional[Path] = None) -> List[Path]:
        """
        批量生成视频

        Args:
            shots: 镜头列表，每个元素包含:
                - prompt: 场景描述
                - scene_name: 场景名称
                - duration: 时长（可选，默认5秒）
                - resolution: 分辨率（可选，默认768P）
                - ratio: 宽高比（可选，默认16:9）
            output_dir: 输出目录

        Returns:
            video_paths: 生成的视频路径列表
        """
        print(f"\n🎬 开始批量生成 {len(shots)} 个视频")
        print("=" * 60)

        results = []
        for i, shot in enumerate(shots, 1):
            print(f"\n[{i}/{len(shots)}] {shot.get('scene_name', f'shot_{i}')}")
            print("-" * 60)

            try:
                video_path = self.generate(
                    prompt=shot["prompt"],
                    scene_name=shot.get("scene_name", f"shot_{i:03d}"),
                    duration=shot.get("duration", 5),
                    resolution=shot.get("resolution", "768P"),
                    ratio=shot.get("ratio", "16:9"),
                    output_dir=output_dir
                )
                results.append(video_path)

            except Exception as e:
                print(f"❌ 生成失败: {e}")
                results.append(None)

        print("\n" + "=" * 60)
        print(f"✅ 批量生成完成: {len([r for r in results if r])}/{len(shots)} 成功")

        return results


# 便捷函数
def generate_video(prompt: str,
                  scene_name: str,
                  duration: int = 5,
                  resolution: str = "768P",
                  ratio: str = "16:9") -> Path:
    """便捷函数：生成单个视频"""
    generator = VideoGenerator()
    return generator.generate(prompt, scene_name, duration, resolution, ratio)


def batch_generate_from_json(json_file: str) -> List[Path]:
    """便捷函数：从JSON文件批量生成"""
    with open(json_file, 'r', encoding='utf-8') as f:
        shots = json.load(f)

    generator = VideoGenerator()
    return generator.batch_generate(shots)


# 命令行入口
if __name__ == "__main__":
    # 测试生成
    test_prompt = """
    一个现代化的企业会议室，明亮整洁。
    大理石会议桌前坐着几位中层管理者，
    他们正在认真讨论季度业绩目标。
    阳光透过落地窗洒进来，气氛严肃而专注。
    """

    print("🎬 MiniMax H3 视频生成器 - 测试模式")
    print("=" * 60)

    try:
        video_path = generate_video(
            prompt=test_prompt.strip(),
            scene_name="test_meeting",
            duration=5,
            resolution="768P"
        )
        print(f"\n🎉 测试成功！视频已保存到: {video_path}")

    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        exit(1)
