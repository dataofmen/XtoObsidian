# X Bookmarks to Obsidian

X(Twitter) 북마크를 매일 자동으로 가져와서 Obsidian 저장소에 마크다운 형식으로 저장하는 도구입니다.

## 주요 기능

- ✅ X(Twitter) 북마크 자동 수집
- ✅ Obsidian 친화적 마크다운 형식으로 변환
- ✅ 매일 자동 동기화 스케줄링
- ✅ 메타데이터 포함 (작성자, 날짜, 참여도 등)
- ✅ 중복 방지 (이미 저장된 북마크는 스킵)
- ✅ 한국어 완전 지원

## 사전 요구사항

### 1. Python 환경
- Python 3.7 이상

### 2. Twitter Developer Account
X API를 사용하기 위해 Twitter Developer 계정이 필요합니다:

1. [Twitter Developer Portal](https://developer.twitter.com/) 접속
2. 개발자 계정 신청 및 승인
3. 새 앱 생성
4. API Keys 및 Bearer Token 발급

**중요**: 북마크 접근을 위해서는 **API v2 Elevated** 접근 권한이 필요할 수 있습니다.

### 3. Obsidian Vault
- 기존 Obsidian vault 또는 새로운 폴더 준비

## 설치 및 설정

### 1. 자동 설치 (권장)

```bash
# 저장소 클론 또는 파일 다운로드 후
python install.py
```

설치 스크립트가 다음을 자동으로 처리합니다:
- 필요한 Python 패키지 설치
- Twitter API 정보 입력 및 설정 파일 생성
- Obsidian vault 경로 설정
- 실행 스크립트 생성

### 2. 수동 설치

1. **패키지 설치**
   ```bash
   pip install -r requirements.txt
   ```

2. **설정 파일 생성**
   ```bash
   cp config.template.json config.json
   ```

3. **config.json 편집**
   ```json
   {
     "twitter": {
       "api_key": "YOUR_API_KEY",
       "api_secret": "YOUR_API_SECRET", 
       "access_token": "YOUR_ACCESS_TOKEN",
       "access_token_secret": "YOUR_ACCESS_TOKEN_SECRET",
       "bearer_token": "YOUR_BEARER_TOKEN"
     },
     "obsidian_vault_path": "/path/to/your/obsidian/vault",
     "bookmarks_folder": "Bookmarks/X"
   }
   ```

## 사용법

### 한 번만 실행 (테스트)
```bash
python x_bookmarks_to_obsidian.py --once
```

또는
```bash
./run_sync.sh --once    # Unix/Mac
run_sync.bat --once     # Windows
```

### 자동 스케줄러 실행
```bash
python x_bookmarks_to_obsidian.py
```

또는
```bash
./run_sync.sh    # Unix/Mac
run_sync.bat     # Windows
```

스케줄러는 매일 오전 9시에 북마크를 자동으로 동기화합니다.

## 출력 형식

각 북마크는 다음과 같은 마크다운 파일로 저장됩니다:

```markdown
---
id: 1234567890
url: https://x.com/i/web/status/1234567890
author: "사용자 이름"
username: "username"
created_at: "2024-01-01T12:00:00+00:00"
synced_at: "2024-01-01T21:00:00+00:00"
likes: 42
retweets: 10
replies: 5
tags: [x-bookmark, twitter]
---

# 사용자 이름 (@username)

**링크**: https://x.com/i/web/status/1234567890
**작성일**: 2024-01-01 12:00:00

## 내용

트윗 내용이 여기에 표시됩니다...

---

**참여도**: 👍 42 | 🔄 10 | 💬 5
```

## 파일 구조

```
/your-obsidian-vault/
├── Bookmarks/
│   └── X/
│       ├── 20240101_username_1234567890.md
│       ├── 20240101_username_1234567891.md
│       └── ...
```

## 설정 옵션

| 옵션 | 설명 | 기본값 |
|------|------|--------|
| `obsidian_vault_path` | Obsidian vault 경로 | `./obsidian` |
| `bookmarks_folder` | 북마크 저장 폴더 | `Bookmarks/X` |
| `sync_schedule` | 동기화 시간 (24시간 형식) | `09:00` |
| `max_bookmarks_per_sync` | 한 번에 처리할 최대 북마크 수 | `100` |
| `date_format` | 날짜 형식 | `%Y-%m-%d %H:%M:%S` |

## 로그

프로그램 실행 로그는 `x_bookmarks_sync.log` 파일에 저장됩니다.

## 문제 해결

### API 인증 오류
- Twitter Developer Portal에서 API 키가 올바르게 생성되었는지 확인
- Bearer Token이 올바르게 설정되었는지 확인
- API v2 Elevated 접근 권한이 있는지 확인

### 북마크를 가져올 수 없음
- X에서 실제로 북마크한 트윗이 있는지 확인
- API 사용량 제한에 걸리지 않았는지 확인
- 네트워크 연결 상태 확인

### Obsidian에서 파일이 보이지 않음
- Obsidian vault 경로가 올바르게 설정되었는지 확인
- 파일 권한 확인
- Obsidian에서 폴더 새로고침

## 라이센스

MIT License

## 기여

이슈나 개선사항이 있으시면 언제든지 문의해주세요!

## 주의사항

- Twitter API는 사용량 제한이 있습니다
- 개인적인 용도로만 사용하세요
- API 키는 절대 공유하지 마세요