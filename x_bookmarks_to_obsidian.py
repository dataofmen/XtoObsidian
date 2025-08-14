#!/usr/bin/env python3
"""
X (Twitter) Bookmarks to Obsidian Sync Tool
매일 자동으로 X 북마크를 가져와서 옵시디언 저장소로 동기화합니다.
"""

import os
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
import tweepy
import schedule
import time
from typing import List, Dict, Optional

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('x_bookmarks_sync.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class XBookmarkSyncer:
    """X 북마크를 옵시디언으로 동기화하는 클래스"""
    
    def __init__(self, config_path: str = "config.json"):
        self.config = self._load_config(config_path)
        self.api = self._setup_twitter_api()
        self.obsidian_path = Path(self.config.get('obsidian_vault_path', './obsidian'))
        self.bookmarks_folder = self.obsidian_path / self.config.get('bookmarks_folder', 'Bookmarks')
        self.bookmarks_folder.mkdir(parents=True, exist_ok=True)
        
    def _load_config(self, config_path: str) -> Dict:
        """설정 파일 로드"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.error(f"설정 파일을 찾을 수 없습니다: {config_path}")
            raise
        except json.JSONDecodeError:
            logger.error(f"설정 파일 형식이 올바르지 않습니다: {config_path}")
            raise
            
    def _setup_twitter_api(self) -> tweepy.Client:
        """Twitter API 설정"""
        try:
            # OAuth 2.0 User Context 인증 (북마크 엔드포인트를 위해 필요)
            # Bearer Token은 사용자 컨텍스트가 있어야 북마크에 접근 가능
            client = tweepy.Client(
                bearer_token=self.config['twitter']['bearer_token'],
                consumer_key=self.config['twitter']['api_key'],
                consumer_secret=self.config['twitter']['api_secret'],
                access_token=self.config['twitter']['access_token'],
                access_token_secret=self.config['twitter']['access_token_secret'],
                wait_on_rate_limit=True
            )
            return client
        except KeyError as e:
            logger.error(f"설정 파일에서 필요한 키를 찾을 수 없습니다: {e}")
            raise
            
    def get_bookmarks(self) -> List[Dict]:
        """X 북마크 가져오기"""
        try:
            # API v2를 사용해서 북마크 가져오기
            bookmarks = self.api.get_bookmarks(
                expansions=['author_id', 'attachments.media_keys'],
                tweet_fields=['created_at', 'public_metrics', 'context_annotations'],
                user_fields=['username', 'name', 'verified'],
                media_fields=['preview_image_url', 'url']
            )
            
            bookmark_list = []
            if bookmarks.data:
                for tweet in bookmarks.data:
                    bookmark_data = {
                        'id': tweet.id,
                        'text': tweet.text,
                        'created_at': tweet.created_at,
                        'author_id': tweet.author_id,
                        'url': f"https://x.com/i/web/status/{tweet.id}",
                        'metrics': tweet.public_metrics if hasattr(tweet, 'public_metrics') else {}
                    }
                    
                    # 작성자 정보 추가
                    if hasattr(bookmarks, 'includes') and bookmarks.includes.get('users'):
                        for user in bookmarks.includes['users']:
                            if user.id == tweet.author_id:
                                bookmark_data['author'] = {
                                    'username': user.username,
                                    'name': user.name,
                                    'verified': getattr(user, 'verified', False)
                                }
                                break
                    
                    bookmark_list.append(bookmark_data)
                    
            logger.info(f"{len(bookmark_list)}개의 북마크를 가져왔습니다.")
            return bookmark_list
            
        except Exception as e:
            logger.error(f"북마크를 가져오는 중 오류 발생: {e}")
            return []
            
    def bookmark_to_markdown(self, bookmark: Dict) -> str:
        """북마크를 마크다운 형식으로 변환"""
        created_at = bookmark['created_at']
        if isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
        
        author = bookmark.get('author', {})
        author_name = author.get('name', 'Unknown')
        author_username = author.get('username', 'unknown')
        verified_badge = " ✓" if author.get('verified', False) else ""
        
        metrics = bookmark.get('metrics', {})
        likes = metrics.get('like_count', 0)
        retweets = metrics.get('retweet_count', 0)
        replies = metrics.get('reply_count', 0)
        
        markdown = f"""---
id: {bookmark['id']}
url: {bookmark['url']}
author: "{author_name}"
username: "{author_username}"
created_at: "{created_at.isoformat()}"
synced_at: "{datetime.now(timezone.utc).isoformat()}"
likes: {likes}
retweets: {retweets}
replies: {replies}
tags: [x-bookmark, twitter]
---

# {author_name}{verified_badge} (@{author_username})

**링크**: {bookmark['url']}
**작성일**: {created_at.strftime('%Y-%m-%d %H:%M:%S')}

## 내용

{bookmark['text']}

---

**참여도**: 👍 {likes} | 🔄 {retweets} | 💬 {replies}

"""
        return markdown
        
    def save_bookmark(self, bookmark: Dict) -> bool:
        """개별 북마크를 파일로 저장"""
        try:
            markdown_content = self.bookmark_to_markdown(bookmark)
            
            # 파일명 생성 (안전한 파일명으로 변환)
            created_at = bookmark['created_at']
            if isinstance(created_at, str):
                created_at = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
            
            author_username = bookmark.get('author', {}).get('username', 'unknown')
            date_str = created_at.strftime('%Y%m%d')
            filename = f"{date_str}_{author_username}_{bookmark['id']}.md"
            
            file_path = self.bookmarks_folder / filename
            
            # 이미 존재하는 파일은 스킵
            if file_path.exists():
                logger.debug(f"파일이 이미 존재합니다: {filename}")
                return False
                
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(markdown_content)
                
            logger.info(f"북마크 저장 완료: {filename}")
            return True
            
        except Exception as e:
            logger.error(f"북마크 저장 중 오류 발생: {e}")
            return False
            
    def sync_bookmarks(self) -> None:
        """북마크 동기화 실행"""
        logger.info("북마크 동기화를 시작합니다...")
        
        bookmarks = self.get_bookmarks()
        if not bookmarks:
            logger.warning("가져올 북마크가 없습니다.")
            return
            
        saved_count = 0
        for bookmark in bookmarks:
            if self.save_bookmark(bookmark):
                saved_count += 1
                
        logger.info(f"동기화 완료: {saved_count}개의 새로운 북마크가 저장되었습니다.")
        
    def run_scheduler(self) -> None:
        """스케줄러 실행"""
        # 매일 오전 9시에 동기화
        schedule.every().day.at("09:00").do(self.sync_bookmarks)
        
        logger.info("스케줄러가 시작되었습니다. 매일 오전 9시에 북마크를 동기화합니다.")
        logger.info("프로그램을 종료하려면 Ctrl+C를 눌러주세요.")
        
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # 1분마다 체크
        except KeyboardInterrupt:
            logger.info("프로그램이 종료되었습니다.")


def main():
    """메인 함수"""
    import sys
    
    try:
        syncer = XBookmarkSyncer()
        
        if len(sys.argv) > 1 and sys.argv[1] == '--once':
            # 한 번만 실행
            syncer.sync_bookmarks()
        else:
            # 스케줄러 실행
            syncer.run_scheduler()
            
    except Exception as e:
        logger.error(f"프로그램 실행 중 오류 발생: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()