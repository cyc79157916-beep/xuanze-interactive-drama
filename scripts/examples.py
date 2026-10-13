#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
视频生成Skill使用示例
演示如何使用video_generator模块生成视频
"""

from pathlib import Path
from video_generator import VideoGenerator, generate_video, batch_generate_from_json


def example_1_single_video():
    """示例1: 生成单个视频（最简单）"""
    print("\n" + "="*60)
    print("示例1: 生成单个视频")
    print("="*60)

    video_path = generate_video(
        prompt="一个现代化的办公室会议室，阳光透过落地窗洒进来",
        scene_name="simple_test",
        duration=5
    )

    print(f"\n✅ 视频已保存: {video_path}")


def example_2_custom_parameters():
    """示例2: 使用自定义参数"""
    print("\n" + "="*60)
    print("示例2: 自定义参数生成")
    print("="*60)

    generator = VideoGenerator()

    video_path = generator.generate(
        prompt="夜晚的城市街道，霓虹灯闪烁，车水马龙",
        scene_name="night_city",
        duration=8,
        resolution="2K",  # 使用2K高清
        ratio="21:9"      # 电影宽屏比例
    )

    print(f"\n✅ 视频已保存: {video_path}")


def example_3_batch_from_list():
    """示例3: 批量生成（从列表）"""
    print("\n" + "="*60)
    print("示例3: 批量生成视频")
    print("="*60)

    shots = [
        {
            "scene_name": "scene_01_office",
            "prompt": "办公室外景，清晨阳光照射在玻璃幕墙上",
            "duration": 5
        },
        {
            "scene_name": "scene_02_meeting",
            "prompt": "会议室内，管理者们正在开会讨论业绩",
            "duration": 5
        },
        {
            "scene_name": "scene_03_phone",
            "prompt": "办公桌上的手机震动，屏幕显示来电",
            "duration": 5
        }
    ]

    generator = VideoGenerator()
    results = generator.batch_generate(shots)

    successful = [r for r in results if r]
    print(f"\n✅ 成功生成 {len(successful)}/{len(shots)} 个视频")


def example_4_batch_from_json():
    """示例4: 批量生成（从JSON文件）"""
    print("\n" + "="*60)
    print("示例4: 从JSON文件批量生成")
    print("="*60)

    json_file = Path(__file__).parent / "example_shots.json"

    if not json_file.exists():
        print(f"❌ 未找到JSON文件: {json_file}")
        return

    results = batch_generate_from_json(str(json_file))

    successful = [r for r in results if r]
    print(f"\n✅ 成功生成 {len(successful)}/{len(results)} 个视频")


def example_5_error_handling():
    """示例5: 错误处理"""
    print("\n" + "="*60)
    print("示例5: 错误处理示例")
    print("="*60)

    generator = VideoGenerator()

    try:
        # 尝试使用不支持的分辨率
        video_path = generator.generate(
            prompt="测试场景",
            scene_name="test_error",
            resolution="720P"  # 这个分辨率不支持
        )
    except Exception as e:
        print(f"✅ 捕获到预期的错误: {e}")
        print("提示: 应该使用 480P, 768P 或 2K")


def example_6_query_task():
    """示例6: 查询任务状态"""
    print("\n" + "="*60)
    print("示例6: 查询任务状态")
    print("="*60)

    generator = VideoGenerator()

    # 创建任务
    task_id = generator.create_task(
        prompt="一个宁静的公园，阳光洒在草地上",
        duration=5
    )

    # 手动查询状态
    print("\n查询任务状态...")
    task_info = generator.query_status(task_id)
    print(f"状态: {task_info.get('status', 'processing')}")

    # 等待完成
    print("\n等待任务完成...")
    completed_info = generator.wait_for_completion(task_id)

    print(f"✅ 任务完成!")
    print(f"Token消耗: {completed_info.get('token_num', 'N/A')}")


def main():
    """主菜单"""
    print("\n🎬 视频生成Skill使用示例")
    print("=" * 60)
    print("请选择要运行的示例:")
    print()
    print("1. 生成单个视频（最简单）")
    print("2. 使用自定义参数生成")
    print("3. 批量生成（从列表）")
    print("4. 批量生成（从JSON文件）")
    print("5. 错误处理示例")
    print("6. 查询任务状态")
    print("0. 退出")
    print()

    choice = input("请输入选项 (0-6): ").strip()

    examples = {
        "1": example_1_single_video,
        "2": example_2_custom_parameters,
        "3": example_3_batch_from_list,
        "4": example_4_batch_from_json,
        "5": example_5_error_handling,
        "6": example_6_query_task,
    }

    if choice == "0":
        print("\n再见！")
        return

    if choice in examples:
        try:
            examples[choice]()
        except Exception as e:
            print(f"\n❌ 执行出错: {e}")
    else:
        print("\n❌ 无效的选项")


if __name__ == "__main__":
    main()
