# AGENTS.md

## Project architecture

- FastAPI backend entry point: `app.py`.
- Domain modules provide validation, normalization, Vision LLM analysis, safe fallback, workflow orchestration, and SQLite persistence.
- The planned frontend lives under `frontend/` and must use React + TypeScript + Vite.
- Each image is one independent receipt. Drafts are transient until explicit user confirmation; only confirmed receipts are persisted and shown in the calendar.

## TDD and commits

1. Inspect relevant files, tests, and Git status before every task.
2. Write tests before implementation.
3. Run the new tests and verify the expected Red failure.
4. Commit tests separately with a `test:` commit.
5. Implement the smallest change that makes the tests pass.
6. Run focused and full tests.
7. Commit implementation separately with `feat:`, `fix:`, or the appropriate infrastructure prefix.
8. Never combine test and implementation commits or rewrite prior history.

## Testing commands

- Backend: `python -m pytest -q`
- Frontend: `npm run test:run` from `frontend/`
- Frontend build: `npm run build` from `frontend/`
- Automated tests must never call external networks or the real LLM.

## Domain and API rules

- Do not merge receipt images, receipts, or item lists.
- Preserve receipt date as date-only; do not apply timezone shifts.
- Preserve `unitPrice=None` when unreadable; never invent values.
- Validate LLM schema and business rules before returning or storing data.
- LLM results are drafts and must not be auto-confirmed, persisted, or shown on the calendar.
- Only an explicit Confirm request may persist a receipt as `confirmed`.
- Confirmed receipts retain independent IDs and item associations.
- Calendar responses contain confirmed receipts only.
- Keep safe `source`, `reason`, and `warnings` fields without exposing raw exceptions.

## LLM and privacy

- Use the Vision-capable LLM directly; do not add an OCR engine.
- Mock every external LLM call in tests.
- Read API keys only from environment variables such as `VISION_LLM_API_KEY`.
- Never print, store, or commit API keys, raw exception text, image bytes, raw LLM responses, or unnecessary receipt PII.
- Do not persist original images or `analysisRaw` in the MVP.
- Use synthetic data in tests and screenshots.

## Dependencies and runtime

- Prefer the existing standard library and dependencies.
- Ask before network-based package installation when the environment requires approval.
- Do not introduce an ORM or unrelated framework without a documented need and tests.
- SQLite files, caches, `.env`, sample images, and build artifacts must not be committed.

## Git safety

- Work on `feature/receipt-calendar-mvp`; merge to `main` only through a Pull Request.
- Stage exact paths only. Never use `git add .` or `git add -A`.
- Before each commit inspect `git status`, `git diff`, `git diff --cached`, and staged names.
- Never run `git reset --hard`, `git clean`, `git checkout .`, `git restore .`, rebase, force-push, or history rewrite.
- Preserve unrelated user changes and untracked files.

## CI and evidence

- CI test failure must prevent build and deployment jobs from running.
- Do not claim tests, builds, deployments, screenshots, reviews, or API calls that were not actually verified.
- Record plans and evidence in `PLAN.md` and `docs/evidence/`.
- Perform an independent review and address substantive findings with a dedicated fix commit.
