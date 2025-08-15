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
import webbrowser
import requests
import secrets
import base64
import hashlib
from urllib.parse import parse_qs, urlparse, urlencode
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading
from typing import List, Dict, Optional
import mimetypes
from urllib.parse import urlparse as url_parse

# OAuth 2.0에서 HTTP 허용 (로컬 개발용)
os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'
# OAuth 2.0 엄격한 검증 비활성화
os.environ['OAUTHLIB_RELAX_TOKEN_SCOPE'] = '1'
# OAuth 2.0 state 검증 비활성화  
os.environ['OAUTHLIB_IGNORE_INVALID_STATE'] = '1'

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


class OAuth2Handler(BaseHTTPRequestHandler):
    """OAuth 2.0 콜백 처리를 위한 HTTP 핸들러"""
    
    def do_GET(self):
        if self.path.startswith('/callback'):
            query_params = parse_qs(urlparse(self.path).query)
            if 'code' in query_params:
                self.server.auth_code = query_params['code'][0]
                self.send_response(200)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                self.wfile.write(b'<html><body><h1>Success!</h1><p>You can close this window.</p></body></html>')
            elif 'error' in query_params:
                self.server.error = query_params['error'][0]
                self.send_response(400)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                self.wfile.write(f'<html><body><h1>Error: {query_params["error"][0]}</h1></body></html>'.encode())
            else:
                self.send_response(400)
                self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()
    
    def log_message(self, format, *args):
        return


class XBookmarkSyncer:
    """X 북마크를 옵시디언으로 동기화하는 클래스"""
    
    def __init__(self, config_path: str = "config.json"):
        self.config = self._load_config(config_path)
        self.access_token = self._get_or_refresh_token()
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
    
    def _get_or_refresh_token(self) -> str:
        """OAuth 2.0 토큰 가져오기 또는 새로운 인증 수행"""
        token_file = "access_token.json"
        
        # 기존 토큰 파일이 있는지 확인
        if os.path.exists(token_file):
            try:
                with open(token_file, 'r', encoding='utf-8') as f:
                    token_data = json.load(f)
                    return token_data['access_token']
            except (json.JSONDecodeError, KeyError):
                logger.warning("기존 토큰 파일이 손상되었습니다. 새로운 인증을 진행합니다.")
        
        # 새로운 OAuth 2.0 인증 수행
        return self._perform_oauth2_auth()
    
    def _generate_pkce(self):
        """PKCE code challenge 생성"""
        code_verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode('utf-8').rstrip('=')
        code_challenge = base64.urlsafe_b64encode(
            hashlib.sha256(code_verifier.encode('utf-8')).digest()
        ).decode('utf-8').rstrip('=')
        return code_verifier, code_challenge

    def _perform_oauth2_auth(self) -> str:
        """OAuth 2.0 인증 수행 (직접 구현)"""
        client_id = self.config['twitter']['client_id']
        client_secret = self.config['twitter']['client_secret']
        redirect_uri = self.config['twitter']['redirect_uri']
        
        # PKCE 생성
        code_verifier, code_challenge = self._generate_pkce()
        state = secrets.token_urlsafe(32)
        
        # 인증 URL 생성
        auth_params = {
            'response_type': 'code',
            'client_id': client_id,
            'redirect_uri': redirect_uri,
            'scope': 'tweet.read users.read bookmark.read offline.access',
            'state': state,
            'code_challenge': code_challenge,
            'code_challenge_method': 'S256'
        }
        
        auth_url = f"https://twitter.com/i/oauth2/authorize?{urlencode(auth_params)}"
        logger.info(f"브라우저에서 인증을 완료하세요: {auth_url}")
        
        # 브라우저에서 인증 URL 열기
        webbrowser.open(auth_url)
        
        # 로컬 서버를 시작하여 콜백 처리
        server = HTTPServer(('127.0.0.1', 8080), OAuth2Handler)
        server.auth_code = None
        server.error = None
        
        logger.info("인증 코드를 기다리는 중...")
        
        # 서버를 별도 스레드에서 실행
        def run_server():
            try:
                server.handle_request()
            except Exception as e:
                logger.error(f"서버 오류: {e}")
        
        server_thread = threading.Thread(target=run_server)
        server_thread.daemon = True
        server_thread.start()
        
        # 사용자가 인증을 완료할 때까지 대기
        timeout = 300  # 5분
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            if hasattr(server, 'auth_code') and server.auth_code is not None:
                break
            if hasattr(server, 'error') and server.error is not None:
                raise Exception(f"인증 오류: {server.error}")
            time.sleep(1)
        else:
            raise Exception("인증 타임아웃")
        
        if not server.auth_code:
            raise Exception("인증 코드를 받지 못했습니다")
        
        logger.info("인증 코드 획득 성공, 액세스 토큰 요청 중...")
        
        # 액세스 토큰 요청
        token_data = {
            'grant_type': 'authorization_code',
            'code': server.auth_code,
            'redirect_uri': redirect_uri,
            'code_verifier': code_verifier,
            'client_id': client_id
        }
        
        # Basic Authentication 헤더 생성
        credentials = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
        headers = {
            'Authorization': f'Basic {credentials}',
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        response = requests.post(
            'https://api.twitter.com/2/oauth2/token',
            data=token_data,
            headers=headers
        )
        
        if response.status_code != 200:
            logger.error(f"토큰 요청 실패: {response.status_code} - {response.text}")
            raise Exception(f"토큰 요청 실패: {response.status_code}")
        
        token_response = response.json()
        logger.info("액세스 토큰 획득 성공!")
        
        # 토큰 정보를 파일에 저장
        token_data = {
            'access_token': token_response['access_token'],
            'refresh_token': token_response.get('refresh_token'),
            'token_type': token_response.get('token_type', 'bearer'),
            'expires_in': token_response.get('expires_in'),
            'scope': token_response.get('scope'),
            'created_at': time.time()
        }
        
        with open('access_token.json', 'w', encoding='utf-8') as f:
            json.dump(token_data, f, indent=2)
        
        return token_response['access_token']
            
    def _setup_twitter_api(self) -> tweepy.Client:
        """Twitter API 설정"""
        try:
            # OAuth 2.0 User Context를 위한 직접적인 방법
            # Tweepy Client에서 OAuth 2.0 Bearer Token을 사용
            import tweepy.auth
            
            # OAuth 2.0 Bearer Token Auth 생성
            auth = tweepy.OAuth2BearerHandler(self.access_token)
            
            # 클라이언트 생성
            client = tweepy.Client(
                bearer_token=self.access_token,
                wait_on_rate_limit=True
            )
            
            logger.info("Twitter API 클라이언트가 생성되었습니다.")
            return client
            
        except Exception as e:
            logger.error(f"Twitter API 설정 중 오류 발생: {e}")
            # 토큰이 문제일 수 있으므로 재인증 유도
            if os.path.exists("access_token.json"):
                os.remove("access_token.json")
                logger.info("토큰 파일이 삭제되었습니다. 재실행하면 새로운 인증이 진행됩니다.")
            raise
    
    def get_tweet_thread(self, tweet_id: str, author_id: str) -> List[Dict]:
        """트윗 스레드 가져오기 (Rate limit 최적화)"""
        thread_tweets = []
        
        try:
            # Rate limit 고려 - 스레드 검색을 보다 신중하게 처리
            logger.debug(f"스레드 검색 시도: 트윗 {tweet_id}")
            
            # 작성자 username을 캐시에서 가져오거나 가져오기
            if not hasattr(self, '_username_cache'):
                self._username_cache = {}
            
            if author_id not in self._username_cache:
                try:
                    user = self.api.get_user(id=author_id)
                    self._username_cache[author_id] = user.data.username if user.data else "unknown"
                except Exception:
                    self._username_cache[author_id] = "unknown"
            
            username = self._username_cache[author_id]
            
            if username == "unknown":
                logger.warning(f"사용자 ID {author_id}의 username을 찾을 수 없어 스레드 검색을 건너뜁니다.")
                return []
            
            # 간단한 스레드 검색 (conversation_id 기반)
            try:
                # 최근 7일 내 트윗만 검색 (API 제한)
                thread_search = self.api.search_recent_tweets(
                    query=f"conversation_id:{tweet_id} from:{username}",
                    expansions=['author_id', 'attachments.media_keys'],
                    tweet_fields=['created_at', 'public_metrics', 'conversation_id'],
                    media_fields=['preview_image_url', 'url', 'type', 'media_key'],
                    max_results=self.config.get('max_thread_length', 20)
                )
                
                if thread_search.data:
                    for tweet in thread_search.data:
                        tweet_data = {
                            'id': tweet.id,
                            'text': tweet.text,
                            'created_at': tweet.created_at,
                            'author_id': tweet.author_id,
                            'url': f"https://x.com/i/web/status/{tweet.id}",
                            'metrics': tweet.public_metrics if hasattr(tweet, 'public_metrics') else {},
                            'media': []
                        }
                        
                        # 미디어 정보 추가
                        if hasattr(tweet, 'attachments') and tweet.attachments and 'media_keys' in tweet.attachments:
                            if hasattr(thread_search, 'includes') and thread_search.includes.get('media'):
                                for media in thread_search.includes['media']:
                                    if media.media_key in tweet.attachments['media_keys']:
                                        media_data = {
                                            'media_key': media.media_key,
                                            'type': media.type,
                                            'url': getattr(media, 'url', None),
                                            'preview_image_url': getattr(media, 'preview_image_url', None)
                                        }
                                        tweet_data['media'].append(media_data)
                        
                        thread_tweets.append(tweet_data)
                
                # 시간순으로 정렬
                thread_tweets.sort(key=lambda x: x['created_at'])
                
                if len(thread_tweets) > 1:
                    logger.info(f"트윗 {tweet_id}: {len(thread_tweets)}개 스레드 발견")
                
            except Exception as e:
                # Rate limit 오류 시 조용히 넘어가기
                if "rate limit" in str(e).lower():
                    logger.warning(f"Rate limit으로 인한 스레드 검색 건너뜀: 트윗 {tweet_id}")
                    return []
                else:
                    raise e
                    
            return thread_tweets
            
        except Exception as e:
            logger.warning(f"스레드 가져오기 실패 (트윗 {tweet_id}): {e}")
            return []
    
    
    def download_image(self, image_url: str, filename: str) -> bool:
        """이미지 다운로드"""
        try:
            # 이미지 저장 폴더 생성
            images_folder = self.bookmarks_folder / "images"
            images_folder.mkdir(exist_ok=True)
            
            response = requests.get(image_url, stream=True, timeout=30)
            response.raise_for_status()
            
            # 파일 확장자 결정
            content_type = response.headers.get('content-type', '')
            if 'image/jpeg' in content_type or 'image/jpg' in content_type:
                ext = '.jpg'
            elif 'image/png' in content_type:
                ext = '.png'
            elif 'image/gif' in content_type:
                ext = '.gif'
            elif 'image/webp' in content_type:
                ext = '.webp'
            else:
                # URL에서 확장자 추출 시도
                parsed_url = url_parse(image_url)
                path = parsed_url.path
                if '.' in path:
                    ext = '.' + path.split('.')[-1].split('?')[0]
                else:
                    ext = '.jpg'  # 기본값
            
            file_path = images_folder / f"{filename}{ext}"
            
            with open(file_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
            
            logger.debug(f"이미지 다운로드 완료: {file_path.name}")
            return True
            
        except Exception as e:
            logger.warning(f"이미지 다운로드 실패 {image_url}: {e}")
            return False
            
    def get_bookmarks(self) -> List[Dict]:
        """X 북마크 가져오기 (스레드와 미디어 포함)"""
        try:
            logger.info("북마크 API 호출을 시도합니다...")
            
            # API v2를 사용해서 북마크 가져오기
            bookmarks = self.api.get_bookmarks(
                expansions=['author_id', 'attachments.media_keys'],
                tweet_fields=['created_at', 'public_metrics', 'context_annotations', 'conversation_id'],
                user_fields=['username', 'name', 'verified'],
                media_fields=['preview_image_url', 'url', 'type', 'media_key']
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
                        'metrics': tweet.public_metrics if hasattr(tweet, 'public_metrics') else {},
                        'media': [],
                        'thread': [],
                        'is_thread': False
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
                    
                    # 미디어 정보 추가
                    if hasattr(tweet, 'attachments') and tweet.attachments and 'media_keys' in tweet.attachments:
                        if hasattr(bookmarks, 'includes') and bookmarks.includes.get('media'):
                            for media in bookmarks.includes['media']:
                                if media.media_key in tweet.attachments['media_keys']:
                                    media_data = {
                                        'media_key': media.media_key,
                                        'type': media.type,
                                        'url': getattr(media, 'url', None),
                                        'preview_image_url': getattr(media, 'preview_image_url', None)
                                    }
                                    bookmark_data['media'].append(media_data)
                    
                    # 트윗 스레드 가져오기 (rate limit 고려하여 선택적으로 실행)
                    if self.config.get('fetch_threads', True):
                        try:
                            thread_tweets = self.get_tweet_thread(tweet.id, tweet.author_id)
                            if len(thread_tweets) > 1:  # 스레드가 있는 경우
                                bookmark_data['thread'] = thread_tweets
                                bookmark_data['is_thread'] = True
                                logger.info(f"트윗 {tweet.id}: {len(thread_tweets)}개 스레드 발견")
                        except Exception as e:
                            logger.warning(f"트윗 {tweet.id} 스레드 가져오기 실패: {e}")
                    
                    bookmark_list.append(bookmark_data)
                    
            logger.info(f"{len(bookmark_list)}개의 북마크를 가져왔습니다.")
            return bookmark_list
            
        except tweepy.Unauthorized as e:
            logger.error(f"인증 오류 (401 Unauthorized): {e}")
            logger.error("토큰이 만료되었거나 권한이 없습니다. 재인증이 필요합니다.")
            # 토큰 파일 삭제하여 재인증 유도
            if os.path.exists("access_token.json"):
                os.remove("access_token.json")
                logger.info("토큰 파일이 삭제되었습니다. 다시 실행하면 재인증이 진행됩니다.")
            return []
        except tweepy.Forbidden as e:
            logger.error(f"권한 없음 (403 Forbidden): {e}")
            logger.error("북마크에 접근할 권한이 없습니다. 앱 권한을 확인해주세요.")
            return []
        except tweepy.NotFound as e:
            logger.error(f"리소스를 찾을 수 없음 (404): {e}")
            return []
        except tweepy.TooManyRequests as e:
            logger.error(f"Rate limit 초과 (429): {e}")
            logger.error("잠시 후에 다시 시도해주세요.")
            return []
        except Exception as e:
            logger.error(f"북마크를 가져오는 중 오류 발생: {e}")
            logger.error(f"오류 타입: {type(e).__name__}")
            return []
            
    def bookmark_to_markdown(self, bookmark: Dict) -> str:
        """북마크를 마크다운 형식으로 변환 (스레드와 미디어 포함)"""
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
        
        # 기본 frontmatter
        is_thread = bookmark.get('is_thread', False)
        media_count = len(bookmark.get('media', []))
        thread_count = len(bookmark.get('thread', []))
        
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
is_thread: {is_thread}
thread_count: {thread_count}
media_count: {media_count}
tags: [x-bookmark, twitter{', thread' if is_thread else ''}{', media' if media_count > 0 else ''}]
---

# {author_name}{verified_badge} (@{author_username})

**링크**: {bookmark['url']}
**작성일**: {created_at.strftime('%Y-%m-%d %H:%M:%S')}
{f'**스레드**: {thread_count}개 트윗' if is_thread else ''}
{f'**미디어**: {media_count}개 첨부파일' if media_count > 0 else ''}

## 내용

{bookmark['text']}
"""
        
        # 미디어 섹션 추가
        if bookmark.get('media'):
            markdown += "\n## 첨부 미디어\n\n"
            for i, media in enumerate(bookmark['media'], 1):
                media_type = media.get('type', 'unknown')
                
                if media_type == 'photo' and media.get('url'):
                    # 이미지 다운로드 시도
                    image_filename = f"{bookmark['id']}_{i}"
                    if self.download_image(media['url'], image_filename):
                        # 다운로드된 이미지 참조
                        markdown += f"### 이미지 {i}\n"
                        markdown += f"![이미지 {i}](images/{image_filename}.jpg)\n"
                        markdown += f"[원본 이미지]({media['url']})\n\n"
                    else:
                        # 다운로드 실패시 링크만 표시
                        markdown += f"### 이미지 {i}\n"
                        markdown += f"[이미지 보기]({media['url']})\n\n"
                
                elif media_type == 'video' and media.get('preview_image_url'):
                    markdown += f"### 비디오 {i}\n"
                    if media.get('preview_image_url'):
                        # 비디오 썸네일 다운로드
                        thumbnail_filename = f"{bookmark['id']}_video_{i}_thumb"
                        if self.download_image(media['preview_image_url'], thumbnail_filename):
                            markdown += f"![비디오 썸네일](images/{thumbnail_filename}.jpg)\n"
                    markdown += f"[비디오 보기]({bookmark['url']})\n\n"
                
                elif media_type == 'animated_gif' and media.get('preview_image_url'):
                    markdown += f"### GIF {i}\n"
                    # GIF 썸네일 다운로드
                    gif_filename = f"{bookmark['id']}_gif_{i}"
                    if self.download_image(media['preview_image_url'], gif_filename):
                        markdown += f"![GIF](images/{gif_filename}.jpg)\n"
                    markdown += f"[GIF 보기]({bookmark['url']})\n\n"
        
        # 스레드 섹션 추가
        if bookmark.get('is_thread') and bookmark.get('thread'):
            markdown += "\n## 트윗 스레드\n\n"
            for i, thread_tweet in enumerate(bookmark['thread'], 1):
                thread_created_at = thread_tweet['created_at']
                if isinstance(thread_created_at, str):
                    thread_created_at = datetime.fromisoformat(thread_created_at.replace('Z', '+00:00'))
                
                thread_metrics = thread_tweet.get('metrics', {})
                thread_likes = thread_metrics.get('like_count', 0)
                thread_retweets = thread_metrics.get('retweet_count', 0)
                thread_replies = thread_metrics.get('reply_count', 0)
                
                markdown += f"### {i}. 트윗 ({thread_created_at.strftime('%H:%M')})\n\n"
                markdown += f"{thread_tweet['text']}\n\n"
                
                # 스레드 트윗의 미디어 처리
                if thread_tweet.get('media'):
                    for j, media in enumerate(thread_tweet['media'], 1):
                        if media.get('type') == 'photo' and media.get('url'):
                            thread_image_filename = f"{thread_tweet['id']}_{j}"
                            if self.download_image(media['url'], thread_image_filename):
                                markdown += f"![스레드 이미지](images/{thread_image_filename}.jpg)\n"
                            else:
                                markdown += f"[이미지 보기]({media['url']})\n"
                
                markdown += f"[링크]({thread_tweet['url']}) | 👍 {thread_likes} | 🔄 {thread_retweets} | 💬 {thread_replies}\n\n"
                markdown += "---\n\n"
        
        markdown += f"\n**참여도**: 👍 {likes} | 🔄 {retweets} | 💬 {replies}\n\n"
        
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