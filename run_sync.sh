#!/bin/bash
# X Bookmarks to Obsidian 실행 스크립트

cd "$(dirname "$0")"

# 가상환경이 있다면 활성화
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# 프로그램 실행
python3 x_bookmarks_to_obsidian.py "$@"
