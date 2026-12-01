# Receipt Calendar AI Plan

## Goal

Deliver a submission-ready Receipt Calendar MVP where each uploaded image is an independent receipt, Vision LLM results remain drafts until explicit confirmation, confirmed receipts persist in SQLite, and confirmed receipts appear in a monthly calendar.

## Current state (verified 2026-12-01)

- FastAPI backend with health, analyze, confirm, receipt list/detail, and monthly calendar APIs.
- Vision LLM adapter, normalization, validation, and manual fallback are implemented.
- SQLite repository persists confirmed receipts and their items.
- Backend suite: 104 passed. Frontend suite: 19 passed. Frontend production build: passed.
- Default Vision model: `gpt-5.6-luna`; BAZE Gateway configuration is documented and credentials remain environment-only.
- `sample0.jpg`, `sample1.jpg`, local SQLite, caches, and unrelated working-tree entries are not submission artifacts.

## Remaining sequence

1. Address review findings and record a dedicated fix commit.
2. Capture authentic local application screenshots and verify Docker locally.
3. If authorized, perform one minimal synthetic real LLM call and record only safe result fields.
4. Configure GitHub access, push the branch, create the PR, run hosted CI, and merge only with permission. (PR #6/CI merge verification completed.)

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

- [x] Frontend foundation and tests
- [x] Calendar UI and tests
- [x] Upload/review/edit/confirm flow
- [x] CSV/TSV export
- [x] README and AGENTS.md aligned with implementation
- [x] Docker and CI test/build gates; deployment health remains unverified
- [x] Independent review and fix commit
- [ ] Evidence index and authentic screenshots
- [x] PR #6 created, CI passed, and merge verified
