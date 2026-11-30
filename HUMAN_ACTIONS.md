# 사용자 조치 사항

## 1. GitHub 접근 권한 설정 및 확인

이유: 현재 Git remote와 GitHub CLI 인증이 설정되어 있지 않아 branch push, Pull Request 생성, CI 확인 및 merge를 진행할 수 없습니다.

절차:

1. GitHub CLI가 없다면 <https://cli.github.com/>에서 설치합니다.
2. PowerShell에서 `gh auth login`을 실행하고 브라우저 로그인을 완료합니다.
3. `gh auth status`로 인증 상태를 확인합니다.
4. 필요하면 프로젝트 루트에서 다음 명령으로 remote를 추가합니다.

   `git remote add origin https://github.com/ABKobo/Receipt-Calendar.git`

5. 토큰을 노출하지 않은 `gh auth status` 결과를 전달합니다.

예상 결과: `ABKobo/Receipt-Calendar`에 대한 인증된 접근이 확인됩니다.

## 2. Docker 실행 및 빌드 증거 확보

이유: 로컬 검증 당시 Docker daemon이 실행되고 있지 않았습니다.

절차:

1. Docker Desktop을 설치하거나 실행합니다.
2. `docker version`을 실행하여 Client와 Server가 모두 표시되는지 확인합니다.
3. 프로젝트 루트에서 `docker compose build`를 실행합니다.
4. 빌드 결과를 전달합니다.

## 3. 실제 애플리케이션 화면 증거 캡처

백엔드와 프론트엔드를 로컬에서 실행한 뒤 이미지 업로드, Draft 검토, 수정 및 Confirm, Calendar, Receipt 상세 정보, CSV/TSV Export 화면을 실제로 캡처합니다.

실제 실행 화면만 사용해야 합니다. API key, 실제 영수증 개인정보, 원본 이미지의 민감한 내용이 화면이나 캡처에 포함되지 않도록 합니다.

## 4. 합성 데이터로 실제 LLM Smoke Test 1회 승인

이유: 과제 기준상 실제 LLM 호출 성공 증거가 최소 1회 필요합니다. 자동화 테스트에서는 의도적으로 mock만 사용합니다.

사전 조건:

1. Smoke Test를 실행할 동일한 PowerShell 환경에 `VISION_LLM_API_KEY`를 설정합니다. key 값은 채팅, 소스 코드, 로그 또는 스크린샷에 절대 입력하거나 기록하지 않습니다.
2. `VISION_LLM_MODEL=gpt-4o-mini`를 설정합니다.
3. 최소 합성 이미지와 1회 요청에 발생할 소액 비용을 확인하고 승인합니다.

예상 결과: SDK retry와 application retry가 비활성화된 상태에서 요청이 정확히 1회 실행되고, `source=llm`, `status=draft`와 같은 안전한 필드만 확인됩니다.

확인 방법: `SET/NOT SET`, 모델명, 요청 횟수, source, status, 안전한 reason code, 안전한 warnings만 보고합니다. API key, 원본 오류 메시지, image bytes 및 영수증 내용을 보고하지 않습니다.

## 5. CI·배포 접근 권한 설정

이유: Hosted CI, 실패 게이트 증거, 성공 실행 증거, Pull Request 생성 및 merge에는 GitHub 접근 권한과 배포 provider 계정이 필요합니다.

GitHub 인증 후 절차:

1. 1번 항목의 방법으로 `origin`을 추가합니다.
2. `feature/receipt-calendar-mvp` branch를 force push 없이 push합니다.
3. `main`을 대상으로 Pull Request를 생성하고 `.github/workflows/ci.yml`을 실행합니다.
4. 실제 실패 게이트 URL과 성공 check URL을 `docs/evidence/README.md`에 기록합니다. 어느 상태도 만들어내거나 추측해서는 안 됩니다.
5. 선택한 배포 provider에 환경변수 또는 secret manager를 사용해 설정하고, 실제 health URL과 배포 실행 결과를 기록합니다.
