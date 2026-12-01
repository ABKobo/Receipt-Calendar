# 사용자가 직접 수행해야 할 작업

자동으로 완료할 수 없는 항목만 정리한 문서입니다. API 키와 영수증 개인정보는 채팅, 코드, 로그, 스크린샷에 입력하지 마세요.

## 1. 실제 LLM 연결 확인

자동 테스트는 외부 LLM을 호출하지 않습니다. 실제 분석 기능을 확인하려면 사용자가 승인한 Gateway 또는 OpenAI 자격 증명이 필요합니다.

BAZE Gateway 모델 `gpt-5.6-luna`을 사용하는 경우, 백엔드를 실행하는 같은 PowerShell 창에서 다음을 입력합니다.

```powershell
$env:VISION_LLM_PROVIDER = "baze"
$env:BAZE_API_KEY = "여기에 승인된 BAZE API 키 입력"
$env:BAZE_BASE_URL = "https://factchat-cloud.mindlogic.ai/v1/gateway"
$env:VISION_LLM_MODEL = "gpt-5.6-luna"
```

키 값은 출력하지 말고 설정 여부만 확인합니다.

```powershell
if ($env:BAZE_API_KEY) { "BAZE KEY: SET" } else { "BAZE KEY: NOT SET" }
```

그 다음 `python -m uvicorn app:app --port 8000`으로 서버를 실행합니다. 프론트엔드에서 합성 테스트 이미지로 한 번 분석하고, 결과가 `source=llm`, `status=draft`인지 확인합니다. 실패 시 안전한 `reason` 코드만 전달합니다.

## 2. 실제 애플리케이션 화면 캡처

PowerShell 창 1:

```powershell
python -m uvicorn app:app --port 8000
```

PowerShell 창 2:

```powershell
cd frontend
npm.cmd run dev
```

브라우저에서 `http://127.0.0.1:5173/`을 열고 달력, 스캔 상태, 편집 가능한 Draft, Confirm 후 달력, 상세 화면, CSV/TSV 내보내기를 캡처합니다. API 키, 계정 토큰, 실제 개인정보가 보이지 않는지 확인한 뒤 `docs/evidence/screenshots/`에 저장합니다.

## 3. Docker 로컬 검증

Docker Desktop을 실행한 뒤 프로젝트 루트에서 실행합니다.

```powershell
docker version
docker compose build
docker compose up
```

다른 PowerShell 창에서 `Invoke-WebRequest http://127.0.0.1:8000/health`를 실행하여 HTTP 200과 `{"status":"ok"}`를 확인합니다. 종료할 때는 실행 중인 창에서 `Ctrl+C`를 누릅니다.

## 4. 배포 health 확인

배포 플랫폼에서 Dockerfile 기반 서비스를 만들고 `BAZE_API_KEY` 또는 `VISION_LLM_API_KEY`를 Secret 환경변수로 등록합니다. 배포 후 `https://<배포-도메인>/health`에서 HTTP 200을 확인합니다. 키를 저장소나 일반 파일에 넣지 않습니다.

## 결과를 전달하는 방법

다음 정보만 보내 주세요: 배포 health URL, Docker health 결과, 실제 LLM 결과의 `source/status/reason/warnings`, 개인정보와 키를 제거한 화면 캡처 경로.
