# Human actions

## 1. Authorize/verify GitHub access

Why: no Git remote or GitHub CLI authentication is currently configured, so push, PR creation, CI verification, and merge cannot be completed locally.

Steps:

1. Install GitHub CLI from <https://cli.github.com/> if it is not installed.
2. Run `gh auth login` and complete the browser login.
3. Verify with `gh auth status`.
4. Add the repository remote if needed:

   `git remote add origin https://github.com/ABKobo/Receipt-Calendar.git`

5. Report the output of `gh auth status` without exposing tokens.

Expected result: authenticated access to `ABKobo/Receipt-Calendar`.

## 2. Start Docker for build evidence

Why: Docker CLI/daemon was unavailable during local verification.

Steps:

1. Install or start Docker Desktop.
2. Confirm `docker version` shows both client and server.
3. Run `docker compose build` from the project root.
4. Report the build result.

## 3. Capture authentic application evidence

Run the backend and frontend locally, then capture only real screens for upload, draft review, confirmation, Calendar, details, and export. Do not include API keys or real receipt PII.

## 4. Authorize one real synthetic LLM smoke test

Why: the rubric requires evidence of at least one successful real LLM call; all
automated tests intentionally use mocks.

Prerequisites:

1. Set `VISION_LLM_API_KEY` in the same PowerShell environment used to launch
   the smoke-test command. Never paste the value into chat, source, logs, or a
   screenshot.
2. Set `VISION_LLM_MODEL=gpt-4o-mini`.
3. Confirm that one minimal synthetic image/request is approved and that its
   small API cost is acceptable.

Expected result: exactly one request with SDK and application retries disabled,
returning only safe fields such as `source=llm` and `status=draft`.

How to verify: report only SET/NOT SET, model name, request count, source,
status, safe reason code, and safe warnings. Do not report the key, raw error,
image bytes, or receipt contents.

## 5. Configure deployment/CI access

Why: hosted CI, blocked-run evidence, successful-run evidence, PR creation, and
merge require GitHub access and a deployment provider/account.

Steps after GitHub authentication:

1. Add `origin` as documented in section 1.
2. Push `feature/receipt-calendar-mvp` without force.
3. Open a PR to `main` and let `.github/workflows/ci.yml` run.
4. Save the real failed-gate and successful-check URLs in
   `docs/evidence/README.md`; do not fabricate either state.
5. Configure the chosen deployment provider using environment/secret storage,
   then record the real health URL and deployment run.
