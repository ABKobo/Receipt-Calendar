# 사용자 조치 안내

현재 자동으로 완료할 수 없는 작업만 정리했습니다. API 키와 실제 영수증 개인정보는 이 문서에 입력하지 마세요.

## 1. Docker 로컬 검증

Docker Desktop을 실행한 뒤 프로젝트 루트 PowerShell에서 다음을 실행합니다.

```powershell
docker version
docker compose build
docker compose up
```

예상 결과: `http://localhost:8000/health`가 HTTP 200과 `{"status":"ok"}`를 반환합니다.

## 2. 실제 애플리케이션 화면 캡처

자동 브라우저 도구가 현재 Windows Chrome URL을 안전하게 판별하지 못해 직접 캡처가 필요합니다.

1. `python -m uvicorn app:app --port 8000`
2. 새 터미널에서 `cd frontend` 후 `npm.cmd run dev`
3. 브라우저에서 `http://127.0.0.1:5173/` 접속
4. 캘린더, 월별 소비 내역, 스캔 중 표시, Draft 편집, Confirm, 상세/삭제 화면 캡처
5. 키, 토큰, 실제 영수증 개인정보가 화면에 없는지 확인

## 3. 실제 LLM 성공 증거

유료 요청이므로 승인된 Gateway/API 환경변수와 합성 이미지로만 진행합니다.

현재 preflight 결과는 `provider=openai`, `model=gpt-5.6-luna`, `BAZE_API_KEY=NOT SET`입니다. 이 모델이 BAZE Gateway 모델이라면 요청 전에 다음처럼 같은 PowerShell 세션에서 provider와 Gateway 키를 함께 설정해야 합니다. 키 값은 절대 출력하지 마세요.

```powershell
$env:VISION_LLM_PROVIDER = "baze"
$env:BAZE_API_KEY = "<승인된 BAZE 키>"
$env:BAZE_BASE_URL = "https://factchat-cloud.mindlogic.ai/v1/gateway"
$env:VISION_LLM_MODEL = "gpt-5.6-luna"
```

OpenAI를 직접 사용할 경우에는 `VISION_LLM_PROVIDER=openai`, OpenAI에서 실제 지원하는 Vision 모델, `VISION_LLM_API_KEY`를 사용해야 합니다. 두 설정을 섞지 마세요.

1. 키 값은 출력하지 않고 SET 여부만 확인합니다.
2. 요청 횟수는 정확히 1회로 제한합니다.
3. `source`, `status`, 안전한 `reason`, `warnings`만 기록합니다.
4. 성공 조건은 `source=llm`, `status=draft`입니다.

## 4. 배포 검증

배포 provider에 Docker 프로젝트를 연결하고 API 키를 secret/environment variable로 등록합니다. 배포 후 `/health` URL이 HTTP 200과 `{"status":"ok"}`를 반환하는지 확인합니다.

완료 후 Docker 결과, 캡처 경로, 안전한 LLM 결과, 배포 health URL만 보내주세요. 키와 원본 영수증은 보내지 마세요.
