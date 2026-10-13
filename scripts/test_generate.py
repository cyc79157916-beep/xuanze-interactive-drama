#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test generation - Generate key shots first
"""

from video_generator import VideoGenerator
import json
import sys

def main():
    print('Testing key shots generation...')
    print('=' * 60)

    # Load all shots
    with open('shots/episode1_9min.json', 'r', encoding='utf-8') as f:
        all_shots = json.load(f)

    # Select key test shots
    test_indices = [0, 3, 13]  # Shot 1, 4, 14 - office exterior, Chen Hao stressed, cherry box
    test_shots = [all_shots[i] for i in test_indices]

    print('Selected test shots:')
    for i, shot in enumerate(test_shots):
        print(f"  {i+1}. {shot['scene_name']}")
    print('=' * 60)

    try:
        generator = VideoGenerator()
        results = generator.batch_generate(test_shots)

        success_count = len([r for r in results if r])

        print('\n' + '=' * 60)
        print('Test generation completed!')
        print('Success: %d/%d videos' % (success_count, len(results)))
        print('=' * 60)

        if success_count == len(results):
            print('\nNext steps:')
            print('1. Check video quality in ../output/ folder')
            print('2. Verify character consistency')
            print('3. If OK, run: python generate_episode1.py')
            print('4. If NOT OK, we can adjust prompts')

        return 0

    except Exception as e:
        print('\nERROR: Test generation failed')
        print('Error: %s' % str(e))
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
