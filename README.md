# Receipt Calendar AI

Receipt Calendar analyzes receipt images with a Vision-capable LLM, keeps the result as an editable draft, and stores a receipt only after the user explicitly confirms it. Every image creates an independent receipt record.

## Current backend

- FastAPI: `/health`, `/receipts/analyze`, `/receipts/confirm`, `/receipts`, `/receipts/{id}`, `/calendar?month=YYYY-MM`, and `/receipts/export?format=csv|tsv`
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

Set the provider credentials only as environment variables. The default model is `gpt-5.6-luna`; for this BAZE Gateway model, set `VISION_LLM_PROVIDER=baze`, `BAZE_API_KEY`, and `BAZE_BASE_URL`. Never commit `.env`, keys, images, or raw LLM responses.

## Tests

```powershell
python -m pytest -q
```

All automated LLM tests use mocks/fakes and do not call the network.

Frontend setup and tests:

```powershell
cd frontend
npm install
npm run test:run
npm run build
```

Run the frontend dev server in a second terminal with `npm run dev`. The Vite development proxy for `/health`, `/receipts`, and `/calendar` is already configured in `frontend/vite.config.ts`; the backend must be running on port 8000.

## API examples

- `POST /receipts/analyze`: multipart image upload; returns an unconfirmed draft.
- `POST /receipts/confirm`: accepts reviewed JSON and persists it as confirmed.
- `GET /receipts` and `GET /receipts/{id}`: confirmed receipts only.
- `GET /calendar?month=YYYY-MM`: confirmed receipts grouped by date.
- `GET /receipts/export?format=csv` or `format=tsv`: confirmed receipt items.

## Docker

With Docker running:

```powershell
$env:VISION_LLM_PROVIDER = "baze"
$env:BAZE_API_KEY = "<approved-key-in-your-local-session>"
$env:BAZE_BASE_URL = "https://factchat-cloud.mindlogic.ai/v1/gateway"
$env:VISION_LLM_MODEL = "gpt-5.6-luna"
docker compose up --build
```

The API is then available at `http://localhost:8000`. `docker-compose.yml` forwards
these environment variables to the container; it does not contain a key. In CI/CD,
inject the key from the platform secret store (for example, GitHub Actions Secrets)
before running Compose. Never commit `.env`, API keys, or terminal output containing them.

## Product status

Backend analysis, fallback, confirmation, persistence, monthly calendar, and CSV/TSV export APIs are implemented. The React frontend foundation, Calendar UI, navigation, and draft review flow are implemented and tested. Docker runtime verification, hosted CI/deployment evidence, real LLM success evidence, and submission screenshots remain pending.

## Privacy

Original images and raw LLM responses are not persisted by the current MVP repository. Do not use real personal receipts in tests or screenshots.
