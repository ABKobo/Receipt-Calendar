# Receipt Calendar AI Plan

## Goal

Deliver a submission-ready Receipt Calendar MVP where each uploaded image is an independent receipt, Vision LLM results remain drafts until explicit confirmation, confirmed receipts persist in SQLite, and confirmed receipts appear in a monthly calendar.

## Current state

- FastAPI backend with health, analyze, confirm, receipt list/detail, and monthly calendar APIs.
- Vision LLM adapter, normalization, validation, and manual fallback are implemented.
- SQLite repository persists confirmed receipts and their items.
- Backend test suite currently passes; frontend, export, Docker, CI, documentation, review, evidence, and PR remain incomplete.
- `sample0.jpg`, `sample1.jpg`, local SQLite, caches, and unrelated working-tree entries are not submission artifacts.

## Remaining sequence

1. Add React + TypeScript + Vite + Vitest foundation after npm dependency installation is authorized.
2. Write Calendar UI tests first, verify Red, then implement the minimum Calendar UI.
3. Complete the upload/review/edit/confirm user flow with explicit draft state.
4. Add CSV/TSV export with tests.
5. Add README, Dockerfile/Compose, and GitHub Actions with test-gated build/deploy.
6. Perform an independent security, privacy, API, test, and deployment review; address findings in a dedicated fix commit.
7. Collect only authentic evidence, verify GitHub access, create the PR, run CI, and merge only when permitted.

## Test strategy

- Keep external LLM calls mocked in automated tests.
- Preserve test-before-feature commit ordering.
- Cover validation/normalization, fallback, draft-to-confirmed persistence, receipt independence, confirmed-only calendar filtering, UI states, and export correctness.
- Run backend `python -m pytest -q` and frontend `npm run test:run` before integration claims.

## Risks and controls

- npm installation requires network approval: do not install until explicitly authorized.
- Real LLM evidence may incur cost: use only an approved synthetic sample and one minimal call.
- SQLite files, images, API keys, raw LLM responses, and caches must never be committed.
- GitHub/hosting credentials may be unavailable: continue local work and document the exact human action.

## Evidence requirements

- TDD commit ordering and test output.
- Real application screenshots for upload, draft review, confirmation, calendar, detail, and export.
- Mocked LLM tests and one verified real LLM success if authorized.
- Docker build, failed CI gate, successful CI, review report, fix commit, PR URL, merge status, and deployment health.

## Completion checklist

- [ ] Frontend foundation and tests
- [ ] Calendar UI and tests
- [ ] Upload/review/edit/confirm flow
- [ ] CSV/TSV export
- [ ] README and AGENTS.md aligned with implementation
- [ ] Docker and CI test/build/deploy gates
- [ ] Independent review and fix commit
- [ ] Evidence index and authentic screenshots
- [ ] PR created, CI passed, and merge verified
