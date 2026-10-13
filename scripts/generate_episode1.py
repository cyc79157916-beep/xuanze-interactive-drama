#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate Episode 1 videos
"""

from video_generator import batch_generate_from_json
import sys

def main():
    print('Starting Episode 1 video generation...')
    print('=' * 60)
    print('Total shots: 26')
    print('Estimated time: 52-104 minutes (2min per shot)')
    print('=' * 60)

    try:
        results = batch_generate_from_json('shots/episode1_9min.json')

        success_count = len([r for r in results if r])
        total_count = len(results)

        print('\n' + '=' * 60)
        print('Episode 1 generation completed!')
        print('Success: %d/%d videos' % (success_count, total_count))
        print('=' * 60)

        if success_count < total_count:
            print('\nWARNING: Some videos failed to generate')
            print('Please check the logs above for errors')
            return 1

        print('\nAll videos generated successfully!')
        print('Output directory: ../output/')
        return 0

    except Exception as e:
        print('\nERROR: Batch generation failed')
        print('Error: %s' % str(e))
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
