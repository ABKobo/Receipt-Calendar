# AGENTS.md

이 문서는 Receipt Calendar AI를 수정·검토하는 에이전트를 위한 프로젝트 규칙입니다.

## 프로젝트 구조

- FastAPI Backend 진입점은 `app.py`입니다.
- 도메인 모듈은 검증, 정규화, Vision LLM 분석, 안전한 fallback, workflow orchestration, SQLite 저장을 담당합니다.
- React + TypeScript + Vite Frontend는 `frontend/`에 있습니다.
- 이미지 한 장은 독립적인 영수증 하나를 의미합니다. 서로 다른 이미지, 영수증, 품목을 합치지 않습니다.
- 분석 결과는 Draft이며, 사용자가 명시적으로 Confirm하기 전에는 영구 저장하거나 Calendar에 표시하지 않습니다.
- Confirm된 영수증만 SQLite에 저장되고 Calendar에 표시됩니다.

## 작업 시작 전 확인

모든 작업 전에 다음을 확인합니다.

1. 관련 소스와 테스트를 읽습니다.
2. 현재 branch와 `git status`를 확인합니다.
3. 기존 unrelated 변경사항을 식별하고 보존합니다.
4. 변경 범위를 요청된 파일과 기능으로 제한합니다.

## TDD 및 커밋 규칙

1. 구현 전에 테스트를 먼저 작성합니다.
2. 새 테스트를 실행해 예상되는 Red 실패를 확인합니다.
3. 테스트를 `test:` 커밋으로 먼저 커밋합니다.
4. 테스트를 통과시키는 최소 구현만 추가합니다.
5. 관련 테스트와 전체 테스트를 실행합니다.
6. 구현을 `feat:`, `fix:` 또는 적절한 infrastructure prefix로 별도 커밋합니다.
7. 테스트와 구현 커밋을 합치지 않습니다.
8. 기존 커밋을 amend, squash, rebase하거나 history를 다시 쓰지 않습니다.
9. 테스트를 삭제하거나 검증 조건을 약화해 통과시키지 않습니다.

## 테스트 명령

Backend:

```powershell
python -m pytest -q
```

Frontend:

```powershell
cd frontend
npm run test:run
npm run build
```

자동화 테스트는 외부 네트워크와 실제 LLM을 호출하지 않습니다. 외부 LLM 호출은 항상 mock/fake로 대체합니다.

## 도메인 및 API 규칙

- 영수증 이미지, 영수증, 품목 목록을 서로 합치지 않습니다.
- 영수증 날짜는 date-only로 보존하며 timezone 변환을 적용하지 않습니다.
- 판독할 수 없는 `unit_price`는 `None`으로 보존하고 값을 추측하지 않습니다.
- LLM 결과는 반환·저장 전에 schema와 business rule을 검증합니다.
- LLM 결과는 Draft이며 자동 Confirm, 영구 저장, Calendar 표시를 하지 않습니다.
- 사용자의 명시적인 Confirm 요청만 `confirmed` 영수증을 생성할 수 있습니다.
- Confirm된 영수증은 독립적인 ID와 품목 연결을 유지합니다.
- Calendar와 export는 Confirmed 영수증만 대상으로 합니다.
- `source`, `reason`, `warnings` 같은 안전한 진단 정보는 유지하되 raw exception은 노출하지 않습니다.
- Confirm/Update 입력은 서버에서 최종 검증해야 하며, 클라이언트 검증만 신뢰하지 않습니다.

## LLM 및 개인정보 보호

- OCR 엔진을 새로 추가하지 말고 Vision-capable LLM을 직접 사용합니다.
- API Key는 `VISION_LLM_API_KEY` 또는 `BAZE_API_KEY` 같은 환경변수에서만 읽습니다.
- API Key를 출력·저장·커밋·응답에 포함하지 않습니다.
- raw exception message, traceback, 이미지 bytes, raw LLM response, 불필요한 영수증 개인정보를 로그에 남기지 않습니다.
- 원본 이미지와 `analysisRaw`를 MVP DB에 저장하지 않습니다.
- 테스트와 화면 캡처에는 synthetic 데이터를 사용합니다.
- 본 MVP는 사용자 인증과 사용자별 데이터 격리를 제공하지 않으므로 공개 다중 사용자 서비스로 취급하지 않습니다.

## 업로드 및 실행 보안

- 업로드 Content-Type만 믿지 말고 JPEG/PNG signature를 검사합니다.
- 이미지 업로드 최대 크기 제한을 유지합니다.
- 실제 이미지 decode, 해상도, parser/resource 제한을 추가할 때는 테스트와 근거를 함께 작성합니다.
- 파일명, API Key, 원본 exception을 로그에 기록하지 않습니다.
- Docker build context에 실제 영수증, 스크린샷, `.env`, SQLite 파일이 들어가지 않도록 확인합니다.

## 의존성 및 런타임

- 기존 표준 라이브러리와 의존성을 우선 사용합니다.
- 네트워크를 통한 패키지 설치가 필요한 경우 먼저 사용자 승인을 받습니다.
- 별도 근거와 테스트 없이 ORM, framework, OCR 엔진, state management library를 추가하지 않습니다.
- SQLite 파일, cache, `.env`, 샘플 이미지, build artifact를 커밋하지 않습니다.
- 실제 LLM 모델과 provider 설정은 환경변수로 전달하며 코드에 기본 Secret을 넣지 않습니다.

## Git 안전 규칙

- 작업 branch는 `feature/receipt-calendar-mvp`를 사용하고 `main`에는 Pull Request로만 반영합니다.
- 정확한 파일만 stage합니다. `git add .`, `git add -A`를 사용하지 않습니다.
- 커밋 전에 다음을 확인합니다.

```powershell
git status
git diff
git diff --cached
git diff --cached --name-only
```

- 다음 명령은 사용하지 않습니다: `git reset --hard`, `git clean`, `git checkout .`, `git restore .`, force push, rebase, history rewrite.
- 기존 user 변경사항과 untracked 샘플·스크린샷을 임의로 삭제하거나 stage하지 않습니다.
- SQLite DB, API Key, `.env`, 실제 영수증, raw LLM 결과를 커밋하지 않습니다.


## 변경 완료 전 점검

- 관련 신규 테스트와 전체 테스트를 실행합니다.
- Backend와 Frontend 계약이 깨지지 않았는지 확인합니다.
- 이미지 한 장당 영수증 한 건 원칙을 확인합니다.
- Draft 자동 저장·자동 Confirm이 없는지 확인합니다.
- Confirmed 데이터만 Calendar와 export에 나타나는지 확인합니다.
- API Key, raw exception, 영수증 개인정보가 출력되지 않는지 확인합니다.
- 변경 파일과 staged 파일이 요청 범위와 일치하는지 확인합니다.
- 결과 보고에는 실제 실행 결과와 미확인 항목을 구분해 기록합니다.
