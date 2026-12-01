# Receipt Calendar AI

영수증 사진을 스캔하고, 내용을 확인·수정한 뒤 나만의 소비 달력에 저장하는 앱입니다.

## 1. 다운로드

### 준비물

- Windows 10/11
- Python 3.11 이상
- Node.js 20 이상
- npm

Python과 Node.js가 없다면 먼저 공식 사이트에서 설치하세요.

- Python: https://www.python.org/downloads/
- Node.js: https://nodejs.org/

PowerShell에서 프로젝트를 다운로드합니다.

```powershell
git clone https://github.com/ABKobo/Receipt-Calendar.git
cd Receipt-Calendar
```

## 2. 처음 한 번만 설치

프로젝트 폴더에서 Backend를 설치합니다.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

PowerShell에서 스크립트 실행 권한 오류가 나오면 PowerShell을 관리자 권한으로 열고 다음을 한 번 실행한 뒤 다시 시도하세요.

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Frontend도 설치합니다.

```powershell
cd frontend
npm install
cd ..
```

## 3. 앱 실행

앱은 Backend와 Frontend를 각각 실행해야 합니다.

### Backend 실행

첫 번째 PowerShell 창에서 프로젝트 루트로 이동한 뒤 실행합니다.

```powershell
cd "다운로드한 경로\Receipt-Calendar"
.\.venv\Scripts\Activate.ps1
python -m uvicorn app:app --port 8000
```

이 창은 앱을 사용하는 동안 닫지 마세요.

### Frontend 실행

두 번째 PowerShell 창에서 실행합니다.

```powershell
cd "다운로드한 경로\Receipt-Calendar\frontend"
npm.cmd run dev
```

브라우저에서 다음 주소를 엽니다.

```text
http://localhost:5173
```

## 4. 앱 사용 방법

1. 달력에서 원하는 연도와 월을 선택합니다.
2. 달력 아래 업로드 영역에서 영수증 사진을 선택합니다.
3. **스캔** 버튼을 누릅니다.
4. 스캔이 끝나면 Draft 내용을 확인합니다.
5. 틀린 날짜, 카테고리, 품목, 수량, 금액을 직접 수정합니다.
6. 필수 내용이 모두 맞는지 확인한 뒤 **Confirm**을 누릅니다.
7. Confirm한 영수증이 달력에 표시됩니다.
8. 달력의 영수증을 누르면 상세 내용 확인, 수정, 삭제가 가능합니다.
9. 월별 소비 합계와 품목별 내역을 확인하거나 CSV/TSV로 내보낼 수 있습니다.

영수증 사진 한 장은 영수증 한 건으로 처리됩니다. 서로 다른 영수증이나 품목이 합쳐지지 않습니다.

## 5. AI 분석 설정

API Key 없이도 앱의 수동 입력 fallback을 사용할 수 있습니다. AI 스캔을 사용하려면 승인된 BAZE Gateway Key를 준비하세요.

API Key는 이 README나 소스 코드에 입력하지 말고, Backend를 실행하는 같은 PowerShell 창에서만 설정합니다.

```powershell
$env:VISION_LLM_PROVIDER = "baze"
$env:BAZE_API_KEY = "여기에_승인된_API_KEY"
$env:BAZE_BASE_URL = "https://factchat-cloud.mindlogic.ai/v1/gateway"
$env:VISION_LLM_MODEL = "gpt-5.6-luna"
python -m uvicorn app:app --port 8000
```

Key가 설정되었는지만 확인하려면 값을 출력하지 않고 다음 명령을 사용합니다.

```powershell
if ($env:BAZE_API_KEY) { "API KEY: SET" } else { "API KEY: NOT SET" }
```

설정한 환경변수는 현재 PowerShell 창에서 실행하는 Backend에만 적용됩니다. 새 창을 열었다면 다시 설정해야 합니다.

## 6. 실행 중 자주 발생하는 문제

### `127.0.0.1:8000에서 연결을 거부했습니다`

Backend 창이 실행 중인지 확인하세요.

```powershell
python -m uvicorn app:app --port 8000
```

이미 8000번 포트를 사용 중이라는 오류가 나오면 기존 Backend가 이미 실행 중일 수 있습니다. 브라우저에서 다시 `http://localhost:5173`을 열어 보세요.

### `127.0.0.1:5173`이 열리지 않음

Frontend 폴더에서 Vite를 실행했는지 확인하세요.

```powershell
cd frontend
npm.cmd run dev
```

### `Unable to analyze receipt`

- JPG/JPEG 또는 PNG 사진인지 확인합니다.
- 사진 크기가 5MB 이하인지 확인합니다.
- Backend와 Frontend가 모두 실행 중인지 확인합니다.
- AI Key를 설정했다면 Backend를 종료한 후 Key를 설정한 같은 창에서 다시 실행합니다.
- 실패하더라도 API Key나 원본 오류 메시지를 화면에 입력하거나 공유하지 마세요.

### `Unable to save receipt`

Draft에서 날짜, 카테고리, 합계, 품목명, 수량, 품목 금액을 확인하고 비어 있는 값을 입력한 뒤 다시 Confirm하세요. Store name은 비어 있어도 저장할 수 있습니다.

## 7. 서버 종료

Backend 또는 Frontend가 실행 중인 PowerShell 창을 선택하고 다음을 누릅니다.

```text
Ctrl + C
```

두 창 모두 종료해야 앱이 완전히 꺼집니다.

## 8. 개인정보 및 API Key 주의

- API Key를 GitHub, README, 코드, 이미지, 채팅, 로그에 올리지 마세요.
- 실제 개인정보가 있는 영수증 사진을 공개 저장소나 화면 캡처에 사용하지 마세요.
- 원본 영수증 이미지와 원본 LLM 응답은 앱의 영구 저장 대상이 아닙니다.
- 이 앱은 현재 사용자 계정 기능이 없는 로컬용 MVP입니다. 다른 사람과 공개적으로 공유하는 서비스로 사용하지 마세요.
