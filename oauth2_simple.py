#!/usr/bin/env python3
"""
간단한 OAuth 2.0 구현 (tweepy 없이)
"""

import os
import json
import logging
import requests
import webbrowser
import secrets
import base64
import hashlib
from urllib.parse import urlencode, parse_qs, urlparse
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading
import time

logger = logging.getLogger(__name__)

class OAuth2CallbackHandler(BaseHTTPRequestHandler):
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

def generate_pkce():
    """PKCE code challenge 생성"""
    code_verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode('utf-8').rstrip('=')
    code_challenge = base64.urlsafe_b64encode(
        hashlib.sha256(code_verifier.encode('utf-8')).digest()
    ).decode('utf-8').rstrip('=')
    return code_verifier, code_challenge

def get_twitter_oauth2_token(client_id, client_secret, redirect_uri):
    """Twitter OAuth 2.0 토큰 획득"""
    
    # PKCE 생성
    code_verifier, code_challenge = generate_pkce()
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
    
    # 브라우저 열기
    webbrowser.open(auth_url)
    
    # 콜백 서버 시작
    server = HTTPServer(('127.0.0.1', 8080), OAuth2CallbackHandler)
    server.auth_code = None
    server.error = None
    
    logger.info("인증 코드를 기다리는 중...")
    
    def run_server():
        try:
            server.handle_request()
        except Exception as e:
            logger.error(f"서버 오류: {e}")
    
    server_thread = threading.Thread(target=run_server)
    server_thread.daemon = True
    server_thread.start()
    
    # 인증 코드 대기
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
    
    return token_response['access_token']

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # 설정 로드
    with open('config.json', 'r') as f:
        config = json.load(f)
    
    try:
        access_token = get_twitter_oauth2_token(
            config['twitter']['client_id'],
            config['twitter']['client_secret'],
            config['twitter']['redirect_uri']
        )
        
        # 토큰 저장
        token_data = {
            'access_token': access_token,
            'token_type': 'bearer',
            'created_at': time.time()
        }
        
        with open('access_token.json', 'w') as f:
            json.dump(token_data, f, indent=2)
        
        print("✅ OAuth 2.0 인증 성공!")
        print(f"액세스 토큰: {access_token[:20]}...")
        
    except Exception as e:
        print(f"❌ 인증 실패: {e}")