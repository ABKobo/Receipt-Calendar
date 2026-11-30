# Receipt Calendar AI

Receipt Calendar analyzes receipt images with a Vision-capable LLM, keeps the result as an editable draft, and stores a receipt only after the user explicitly confirms it. Every image creates an independent receipt record.

## Current backend

- FastAPI: `/health`, `/receipts/analyze`, `/receipts/confirm`, `/receipts`, `/receipts/{id}`, and `/calendar?month=YYYY-MM`
- SQLite persistence for confirmed receipts and ordered items
- Vision LLM normalization, validation, safe diagnostics, and manual fallback
- No OCR engine is used

## Local backend setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app:app --reload
```

Health check:

```text
GET http://127.0.0.1:8000/health
```

## Configuration

Set `VISION_LLM_API_KEY` only as an environment variable. Optionally set `VISION_LLM_MODEL` (default: `gpt-4o-mini`). Never commit `.env`, keys, images, or raw LLM responses.

## Tests

```powershell
python -m pytest -q
```

All automated LLM tests use mocks/fakes and do not call the network.

## Product status

Backend analysis, fallback, confirmation, persistence, and monthly calendar APIs are implemented. React frontend, export, Docker, CI, deployment, and submission evidence are still in progress; this README will be updated as those items are verified.

## Privacy

Original images and raw LLM responses are not persisted by the current MVP repository. Do not use real personal receipts in tests or screenshots.
