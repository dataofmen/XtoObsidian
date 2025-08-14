#!/usr/bin/env python3
"""
새로운 기능 데모 - 가짜 데이터로 템플릿 테스트
"""

from x_bookmarks_to_obsidian import XBookmarkSyncer
from datetime import datetime, timezone
import json

def create_demo_bookmark_with_media():
    """미디어가 포함된 가짜 북마크 데이터 생성"""
    return {
        'id': '1955999999999999999',
        'text': '새로운 AI 모델 발표! 이미지와 함께 설명드립니다. 스레드로 자세한 내용을 확인하세요! 🚀',
        'created_at': datetime.now(timezone.utc),
        'author_id': '123456789',
        'url': 'https://x.com/i/web/status/1955999999999999999',
        'metrics': {
            'like_count': 1205,
            'retweet_count': 342,
            'reply_count': 89
        },
        'author': {
            'username': 'ai_researcher',
            'name': 'AI Research Lab ✓',
            'verified': True
        },
        'media': [
            {
                'media_key': 'media_key_1',
                'type': 'photo',
                'url': 'https://pbs.twimg.com/media/example1.jpg',
                'preview_image_url': None
            },
            {
                'media_key': 'media_key_2', 
                'type': 'video',
                'url': None,
                'preview_image_url': 'https://pbs.twimg.com/media/example2_thumb.jpg'
            }
        ],
        'is_thread': True,
        'thread': [
            {
                'id': '1955999999999999999',
                'text': '새로운 AI 모델 발표! 이미지와 함께 설명드립니다. 스레드로 자세한 내용을 확인하세요! 🚀',
                'created_at': datetime.now(timezone.utc),
                'author_id': '123456789',
                'url': 'https://x.com/i/web/status/1955999999999999999',
                'metrics': {
                    'like_count': 1205,
                    'retweet_count': 342,
                    'reply_count': 89
                },
                'media': [
                    {
                        'media_key': 'media_key_1',
                        'type': 'photo',
                        'url': 'https://pbs.twimg.com/media/example1.jpg',
                        'preview_image_url': None
                    }
                ]
            },
            {
                'id': '1956000000000000000',
                'text': '2/ 이 모델의 주요 특징은 다음과 같습니다:\n\n✅ 99.2% 정확도\n✅ 실시간 처리 가능\n✅ 경량화된 구조\n\n자세한 벤치마크 결과는 아래 이미지를 참고하세요.',
                'created_at': datetime.now(timezone.utc),
                'author_id': '123456789',
                'url': 'https://x.com/i/web/status/1956000000000000000',
                'metrics': {
                    'like_count': 892,
                    'retweet_count': 178,
                    'reply_count': 45
                },
                'media': [
                    {
                        'media_key': 'media_key_3',
                        'type': 'photo',
                        'url': 'https://pbs.twimg.com/media/benchmark_chart.jpg',
                        'preview_image_url': None
                    }
                ]
            },
            {
                'id': '1956000000000000001',
                'text': '3/ 마지막으로, 이 모델은 오픈소스로 공개될 예정입니다! \n\nGitHub: https://github.com/example/ai-model\nPaper: https://arxiv.org/abs/2024.example\n\n많은 관심과 기대 부탁드립니다! 🎉',
                'created_at': datetime.now(timezone.utc),
                'author_id': '123456789',
                'url': 'https://x.com/i/web/status/1956000000000000001',
                'metrics': {
                    'like_count': 1340,
                    'retweet_count': 445,
                    'reply_count': 123
                },
                'media': []
            }
        ]
    }

def demo_new_template():
    """새로운 템플릿 기능 데모"""
    print("🎨 새로운 마크다운 템플릿 기능 데모")
    
    # 설정 로드
    with open('config.json', 'r') as f:
        config = json.load(f)
    
    # 데모용 syncer 생성
    syncer = XBookmarkSyncer()
    
    # 가짜 북마크 데이터 생성
    demo_bookmark = create_demo_bookmark_with_media()
    
    print("\n📋 가짜 북마크 데이터:")
    print(f"   ID: {demo_bookmark['id']}")
    print(f"   작성자: {demo_bookmark['author']['name']} (@{demo_bookmark['author']['username']})")
    print(f"   텍스트: {demo_bookmark['text'][:50]}...")
    print(f"   미디어: {len(demo_bookmark['media'])}개")
    print(f"   스레드: {len(demo_bookmark['thread'])}개 트윗")
    
    # 마크다운 생성 (이미지 다운로드는 스킵)
    print("\n🔄 마크다운 생성 중...")
    
    # 이미지 다운로드를 스킵하도록 임시로 함수 오버라이드
    original_download_image = syncer.download_image
    syncer.download_image = lambda url, filename: False  # 항상 실패로 처리
    
    markdown_content = syncer.bookmark_to_markdown(demo_bookmark)
    
    # 원래 함수 복구
    syncer.download_image = original_download_image
    
    print("✅ 마크다운 생성 완료!")
    
    # 결과 출력
    print("\n" + "="*60)
    print("📄 생성된 마크다운 내용:")
    print("="*60)
    print(markdown_content)
    print("="*60)
    
    # 파일로 저장
    demo_file_path = "/tmp/demo_bookmark_new_format.md"
    with open(demo_file_path, 'w', encoding='utf-8') as f:
        f.write(markdown_content)
    
    print(f"\n💾 데모 파일 저장: {demo_file_path}")
    
    print("\n🎉 새로운 템플릿 기능 데모 완료!")
    print("\n주요 개선사항:")
    print("✅ 스레드 정보 포함 (is_thread, thread_count)")
    print("✅ 미디어 정보 포함 (media_count, 미디어 타입별 처리)")  
    print("✅ 스레드 전체 내용 표시 (시간순 정렬)")
    print("✅ 각 스레드 트윗의 미디어도 처리")
    print("✅ 태그에 thread, media 자동 추가")
    print("✅ 이미지 다운로드 지원 (실제 URL 시 동작)")

if __name__ == "__main__":
    demo_new_template()