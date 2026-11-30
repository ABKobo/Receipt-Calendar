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
