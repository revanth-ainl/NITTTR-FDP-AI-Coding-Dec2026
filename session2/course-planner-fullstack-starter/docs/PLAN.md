# Plan

Tick a box only after you have checked it works.
**Checkpoint rule:** at the end of each phase, stop, show me the evidence (test output, command output or a screenshot), and wait for my "go" before starting the next phase.

## Phase 1: Plan in detail
- [x] Read AGENTS.md, backend/AGENTS.md and the code in frontend/.
- [x] Expand every phase below into concrete steps, each with a success criterion. Edit this file.
- [x] Add your questions and risks at the end of this file.

### Target layout
```
.env / .env.example / .gitignore / Dockerfile / README.md
backend/pyproject.toml, uv.lock
backend/app/main.py      FastAPI app, routes, static files
backend/app/db.py        the whole SQLite schema and queries
backend/app/auth.py      password hashing, sessions, current-user dependency
backend/app/ai.py        every AI call (swapped for a fake in tests)
backend/app/actions.py   pydantic schemas for AI actions + apply logic
backend/tests/           pytest
frontend/                index.html, login.html, app.js, login.js, styles.css
scripts/start.sh, scripts/stop.sh
data/                    SQLite file, created at runtime, git-ignored
```

## Phase 2: Skeleton in Docker
- [x] FastAPI returns `{"status": "ok"}` at `/api/health`.
- [x] Dockerfile, `scripts/start.sh` and `scripts/stop.sh` work; the app answers at http://localhost:8000.
  Note: port 8000 was taken by another project's container on this machine, so it was checked with `PORT=8010 scripts/start.sh`.

Steps:
1. `uv init` in `backend/`, `uv add fastapi uvicorn`, `uv add --dev pytest httpx`.
   Check: `uv run python -c "import fastapi"` succeeds.
2. `backend/app/main.py` with `GET /api/health`; `backend/tests/test_health.py`.
   Check: `uv run pytest` passes.
3. `.gitignore` (`.env`, `data/`, `.venv/`, `__pycache__/`, `.DS_Store`) and `.env.example` with empty values:
   `APP_USERNAME`, `APP_PASSWORD`, `AI_BASE_URL`, `OPENROUTER_API_KEY`, `AI_MODEL`.
   Check: `git status` does not list `.env` or `data/`.
4. `Dockerfile` (python slim + uv, `uv sync --frozen --no-dev`, runs uvicorn on 0.0.0.0:8000).
5. `scripts/start.sh`: build image, remove any old container, run with `--env-file .env`, `-p 8000:8000`, `-v ./data:/app/data`.
   `scripts/stop.sh`: stop and remove the container.
   Check: after `start.sh`, `curl localhost:8000/api/health` prints `{"status":"ok"}`; after `stop.sh`, curl fails.

## Phase 3: Serve the existing front end
- [x] The current board loads from http://localhost:8000/ and behaves as before.

Steps:
1. Mount `frontend/` with `StaticFiles(html=True)` at `/`, after the `/api` routes. Copy `frontend/` into the image.
   Check: `curl localhost:8000/` returns index.html; `/app.js` and `/styles.css` return 200.
2. Manual check in the browser: add, delete, drag a card, rename a column and the title; reload keeps them (still localStorage).

## Phase 4: Sign-in
- [x] Sign-in page. The user from `.env` is stored with a hashed password.
- [x] Sign out. Anyone not signed in is sent to the sign-in page, and the API answers 401.

Steps:
1. `db.py`: `users(id, username UNIQUE, password_hash)` and `sessions(token_hash, user_id, expires_at)`. DB file `data/app.db`, created on startup.
2. `auth.py`: Argon2 hashing (`pwdlib[argon2]`). On startup, create the `.env` user if missing; if the `.env` password no longer matches, re-hash it.
   Check (test): the stored value starts with `$argon2` and is not the plain password.
3. `POST /api/login` sets a random session token in an HTTP-only, SameSite=Lax cookie (only its SHA-256 hash is stored). `POST /api/logout` deletes the session. `GET /api/me` returns the username.
   Check (tests): wrong password gives 401 and no cookie; right password gives 200 and a cookie with `HttpOnly`; `/api/me` without cookie gives 401; after logout the old cookie gives 401.
4. `login.html` + `login.js`; `app.js` calls `/api/me` first and redirects to `/login.html` on 401. Sign-out button in the header.
   Check: in the browser, opening `/` while signed out lands on the sign-in page; signing in shows the board; sign out returns to sign-in.

## Phase 5: Database and API
- [x] Tables for users, boards, columns and cards. A new user gets the sample course board.
- [x] API routes for the board, columns and cards, with tests.

Steps:
1. Schema in `db.py`: `boards(id, user_id UNIQUE, title)`, `columns(id, board_id, position, name)`, `cards(id, column_id, position, title, type, notes)`, foreign keys on, `ON DELETE CASCADE`.
   Card type is one of Lecture, Lab, Assignment, Quiz. Title 1-80 chars, notes 0-200 chars (same limits as the current form).
2. When a user has no board, create the sample board from `app.js` (5 columns, 9 cards).
3. Routes (all need a session and only touch the caller's board; a card or column of another board gives 404):
   - `GET /api/board` full board as JSON (same shape as today's `board` object).
   - `PATCH /api/board` `{title}`
   - `PATCH /api/columns/{id}` `{name}`
   - `POST /api/cards` `{column_id, title, type, notes}`
   - `PATCH /api/cards/{id}` `{title?, type?, notes?}`
   - `POST /api/cards/{id}/move` `{column_id, position}`
   - `DELETE /api/cards/{id}`
   Check (tests): each route works, each rejects a request without a session (401), invalid input gives 422, and a second user cannot read or change the first user's cards.

## Phase 6: Front end uses the API
- [x] localStorage replaced by API calls. Every existing feature still works.
- [x] Changes survive a container restart.

Steps:
1. Replace `loadBoard`/`saveBoard` with `fetch` calls; after each change, re-render from the board the server returns. Show an error line if a call fails.
2. Add card editing (the requirement lists it; today's app has none): clicking a card opens the same dialog in "Edit card" mode.
3. All user text still set with `textContent`.
   Check: in the browser, add, edit, delete, drag, rename column, rename title; then `stop.sh` + `start.sh`, sign in again, and every change is still there. `grep -n "localStorage\|innerHTML" frontend/` finds nothing.

## Phase 7: AI connection
- [ ] The backend can call the configured model. Manual check: it answers "What is 2 + 2?".
  Not checked yet: needs a real `OPENROUTER_API_KEY` in `.env`.

Steps:
1. `uv add openai`. `ai.py` builds a client from `AI_BASE_URL`, `OPENROUTER_API_KEY`, `AI_MODEL` and exposes one function `complete(messages) -> str`. If the key is empty it raises `AINotConfigured`. Errors are logged without the key.
2. A one-off script `uv run python -m app.ai "What is 2 + 2?"`.
   Check: prints an answer containing 4.

## Phase 8: AI that changes the board
- [x] The AI receives the board as JSON and returns a reply plus a list of actions: create, edit, move, delete.
- [x] Every action is validated before it is applied. Invalid actions are rejected and reported to the user.
- [x] Tests with a fake AI cover each action type and one invalid action.

Steps:
1. `POST /api/chat` `{message, history}` (history kept only in the browser page, last 10 turns). The system prompt holds the rules and the board JSON; the model must answer with JSON `{"reply": str, "actions": [...]}`.
2. `actions.py`: pydantic discriminated union, `extra="forbid"`:
   `create {column_id, title, type, notes}`, `edit {card_id, title?, type?, notes?}`, `move {card_id, column_id, position?}`, `delete {card_id}`. Max 50 actions.
3. Apply: parse the model output (bad JSON gives a friendly error, nothing applied). Validate each action against the schema and against the user's board (ids must exist on that board). Apply valid actions in one transaction; return `{reply, applied, rejected: [{action, reason}], board}`.
   Check (tests with a fake `ai.complete`): one test per action type changes the DB as expected; an action with an unknown card id or bad type is rejected and listed; non-JSON output applies nothing; no session gives 401.

## Phase 9: Chat sidebar
- [ ] A chat sidebar on the board page. After the AI changes cards, the board refreshes.
  Built and covered by fake-AI tests; the browser check with a real model needs the API key.
- [x] Without an API key, the chat says "AI is not configured" instead of failing.

Steps:
1. Sidebar on the right (collapses below the board on narrow screens): message list, input, send button. Messages shown with `textContent`. Rejected actions shown as a short note under the reply.
2. After a reply, re-render the board from the returned `board`.
   Check: "Move all labs to Ready" moves both lab cards and the board updates without reload.
3. With `OPENROUTER_API_KEY` empty, `/api/chat` returns 503 `{"detail": "AI is not configured"}` and the sidebar shows that text.
   Check: test for the 503, and a browser check with the key removed.
4. README (max 15 lines, no emojis): what it is, `.env` setup, start/stop, run tests.

## Questions and risks
Questions (my default in brackets; I will use it unless you say otherwise):
1. Card editing is required but the current front end cannot edit cards. [Add it: click a card to open the dialog in edit mode.]
2. The sign-in user names in `.env`: `APP_USERNAME` and `APP_PASSWORD`. [Use these.]
3. Should chat history be saved in the database? [No. Kept in the page only; it is not in the requirements.]
4. Should the AI also rename columns or the board title? [No. Requirements limit AI to cards.]
5. If some AI actions are valid and some are not: apply the valid ones and report the rest, or apply nothing? [Apply valid ones, report rejected ones.]
6. Which model goes in `AI_MODEL`? [Your choice in `.env`; the code does not hard-code one.]

Risks:
- The model returns invalid JSON or invents ids. Mitigation: strict schema, id checks against the user's board, JSON-mode request, tests with a fake AI.
- Prompt injection through card notes (notes are sent to the model). Mitigation: actions can only touch the caller's own board and pass the same validation as the API; nothing the AI says is rendered as HTML.
- Some OpenRouter models ignore `response_format`. Mitigation: also extract the first JSON object from the text before giving up.
- The `data/` volume is created by Docker as root on Linux and may not be writable. Mitigation: `start.sh` creates `data/` before `docker run`.
- Port 8000 already in use on the machine. `start.sh` will fail with Docker's message; stop the other process.
- `.env` does not exist yet. You need to create it from `.env.example` before Phase 4 can be checked.
