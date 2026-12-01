# Verification record — 2026-12-01

## Local automated verification

- Backend command: `python -m pytest -q`
- Backend result: `103 passed, 1 warning`
- Frontend command: `npm.cmd run test:run -- --reporter=dot`
- Frontend result: `3 test files, 19 tests passed`
- Frontend build: `npm.cmd run build` succeeded with Vite 5.4.21
- External API calls from tests: `0`
- External network calls from tests: `0`

## Product changes verified by tests

- Calendar receipt chips show category labels.
- Calendar no longer shows a confirmed-receipt count.
- Monthly spending summary includes a date-sorted date/item/cost table.
- Selecting an image does not analyze it until `Scan receipt` is pressed.
- Scanning state is shown while analysis is pending.
- Selected image preview is shown between upload and draft review.
- Confirm is disabled until receipt date, category, total, item name, quantity, and amount are present. Store name is optional.

## Remaining evidence

- Authentic browser screenshots are still pending; the Windows browser automation tool could not safely identify the current Chrome URL.
- Docker verification is pending because the Docker daemon is not running.
- A successful real LLM smoke test is not claimed in this record.
- Hosted deployment health is not claimed.
