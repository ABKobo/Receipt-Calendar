# Evidence checklist

Only mark an item verified after collecting the named artifact or URL.

| Rubric | Evidence | Location / URL | Verified |
|---|---|---|---|
| Product | README and run instructions | `README.md` | [x] |
| Product | Upload → draft → edit → confirm screenshot | `docs/evidence/screenshots/` | [ ] |
| Product | Calendar and multiple receipts screenshot | `docs/evidence/screenshots/calendar-multiple-2026-11.png` (synthetic data; two independent receipts on 2026-11-05) | [x] |
| Product | CSV/TSV export evidence | `docs/evidence/` | [ ] |
| TDD | Test-before-feature history | `git log --oneline` | [x] |
| TDD | UI Red/Green tests | commits `2b4ef71`, `568da78` | [x] |
| LLM | Mocked adapter/analyzer/fallback tests | `tests/` | [x] |
| LLM | Successful real LLM call | safe smoke report | [ ] |
| DevOps | Docker build and healthcheck | `docs/evidence/docker-2026-11-30.md` | [x] |
| DevOps | Blocked CI run | `docs/evidence/ci-2026-11-30.md` | [x] |
| DevOps | Successful CI run | `docs/evidence/ci-2026-11-30.md` | [x] |
| Agent | Rules | `AGENTS.md` | [x] |
| Agent | Plan | `PLAN.md` | [x] |
| Agent | Independent review | `docs/evidence/review-2026-11-30.md` | [x] |
| Agent | Review fix commit | `5895b9b` (navigation fix) | [x] |
| GitHub | Pull Request URL | <https://github.com/ABKobo/Receipt-Calendar/pull/1> | [x] |
| GitHub | Merge status | PR #1 merged; verified via GitHub API | [x] |
| Deploy | Health URL | deployment platform | [ ] |

Screenshots must be captured from the real application or CI. Never use mock output as evidence of a real LLM call, and never include keys or receipt PII.

## Latest verification

- Local backend: `103 passed` on 2026-12-01.
- Local frontend: `19 passed`; production build passed on 2026-12-01.
- Verification record: `docs/evidence/verification-2026-12-01.md`.
- Follow-up PR: https://github.com/ABKobo/Receipt-Calendar/pull/2 (merged 2026-12-01, merge commit `03ee43b7ffa9ca9f4f1f3d506940fbc7fbcb3f0e`).
- PR #2 CI: `test`, `frontend`, and `build` all passed.
- Docker daemon, authentic browser screenshots, real LLM success evidence, and deployment health remain unverified.
