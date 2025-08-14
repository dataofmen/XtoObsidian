@echo off
rem X Bookmarks to Obsidian 실행 스크립트

cd /d "%~dp0"

rem 가상환경이 있다면 활성화
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

rem 프로그램 실행
python x_bookmarks_to_obsidian.py %*
