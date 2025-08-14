#!/usr/bin/env python3
"""
X Bookmarks to Obsidian 설치 스크립트
"""

import os
import sys
import subprocess
import json
from pathlib import Path

def install_requirements():
    """필요한 패키지 설치"""
    print("필요한 Python 패키지를 설치합니다...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ 패키지 설치 완료")
    except subprocess.CalledProcessError as e:
        print(f"❌ 패키지 설치 실패: {e}")
        return False
    return True

def create_config():
    """설정 파일 생성"""
    config_path = Path("config.json")
    template_path = Path("config.template.json")
    
    if config_path.exists():
        print("⚠️  config.json 파일이 이미 존재합니다.")
        response = input("덮어쓰시겠습니까? (y/N): ")
        if response.lower() != 'y':
            return True
            
    if not template_path.exists():
        print("❌ config.template.json 파일을 찾을 수 없습니다.")
        return False
        
    print("\n🔧 Twitter API 설정")
    print("Twitter Developer Portal (https://developer.twitter.com/)에서 API 키를 발급받으세요.")
    print()
    
    # 사용자 입력 받기
    config_data = {}
    config_data["twitter"] = {}
    
    api_key = input("API Key: ").strip()
    api_secret = input("API Secret: ").strip()
    access_token = input("Access Token: ").strip()
    access_token_secret = input("Access Token Secret: ").strip()
    bearer_token = input("Bearer Token: ").strip()
    
    if not all([api_key, api_secret, access_token, access_token_secret, bearer_token]):
        print("❌ 모든 API 정보를 입력해주세요.")
        return False
        
    config_data["twitter"]["api_key"] = api_key
    config_data["twitter"]["api_secret"] = api_secret
    config_data["twitter"]["access_token"] = access_token
    config_data["twitter"]["access_token_secret"] = access_token_secret
    config_data["twitter"]["bearer_token"] = bearer_token
    
    print("\n📁 Obsidian 설정")
    obsidian_path = input("Obsidian Vault 경로 (예: /Users/username/Documents/MyVault): ").strip()
    bookmarks_folder = input("북마크 저장 폴더 (기본값: Bookmarks/X): ").strip() or "Bookmarks/X"
    
    config_data["obsidian_vault_path"] = obsidian_path
    config_data["bookmarks_folder"] = bookmarks_folder
    config_data["sync_schedule"] = "09:00"
    config_data["max_bookmarks_per_sync"] = 100
    config_data["date_format"] = "%Y-%m-%d %H:%M:%S"
    
    # 설정 파일 저장
    try:
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config_data, f, indent=2, ensure_ascii=False)
        print(f"✅ 설정 파일이 생성되었습니다: {config_path}")
        return True
    except Exception as e:
        print(f"❌ 설정 파일 생성 실패: {e}")
        return False

def create_run_scripts():
    """실행 스크립트 생성"""
    
    # Unix/Mac용 스크립트
    unix_script = """#!/bin/bash
# X Bookmarks to Obsidian 실행 스크립트

cd "$(dirname "$0")"

# 가상환경이 있다면 활성화
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# 프로그램 실행
python3 x_bookmarks_to_obsidian.py "$@"
"""
    
    with open("run_sync.sh", "w", encoding='utf-8') as f:
        f.write(unix_script)
    os.chmod("run_sync.sh", 0o755)
    
    # Windows용 스크립트
    windows_script = """@echo off
rem X Bookmarks to Obsidian 실행 스크립트

cd /d "%~dp0"

rem 가상환경이 있다면 활성화
if exist "venv\\Scripts\\activate.bat" (
    call venv\\Scripts\\activate.bat
)

rem 프로그램 실행
python x_bookmarks_to_obsidian.py %*
"""
    
    with open("run_sync.bat", "w", encoding='utf-8') as f:
        f.write(windows_script)
        
    print("✅ 실행 스크립트가 생성되었습니다:")
    print("  - run_sync.sh (Unix/Mac)")
    print("  - run_sync.bat (Windows)")

def main():
    """메인 설치 함수"""
    print("=" * 50)
    print("X Bookmarks to Obsidian 설치")
    print("=" * 50)
    
    # 1. 패키지 설치
    if not install_requirements():
        sys.exit(1)
        
    print()
    
    # 2. 설정 파일 생성
    if not create_config():
        sys.exit(1)
        
    print()
    
    # 3. 실행 스크립트 생성
    create_run_scripts()
    
    print()
    print("=" * 50)
    print("✅ 설치 완료!")
    print("=" * 50)
    print()
    print("사용법:")
    print("  한 번만 실행: python x_bookmarks_to_obsidian.py --once")
    print("  또는:          ./run_sync.sh --once")
    print()
    print("  스케줄러 실행: python x_bookmarks_to_obsidian.py")
    print("  또는:          ./run_sync.sh")
    print()
    print("⚠️  중요: Twitter API의 북마크 접근은 API v2 Essential 플랜에서는 제한적입니다.")
    print("   실제 사용을 위해서는 API v2 Elevated 접근 권한이 필요할 수 있습니다.")

if __name__ == "__main__":
    main()