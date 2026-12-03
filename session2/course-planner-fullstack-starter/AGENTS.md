# Course Planner: from front-end demo to product

## Business requirements
- A faculty member signs in and sees their course board (Kanban).
- Five columns that can be renamed. Cards have a title, a type and notes; they can be added, edited, deleted and moved.
- An AI assistant in a sidebar chat answers questions about the board, and can create, edit, move or delete one or more cards when asked (for example "Move all labs to Ready").
- Every change is saved in a database and survives a restart.

## MVP limits
- One sign-in user, with the username and password taken from `.env`. The database must still support many users later.
- One board per user.
- Runs locally in one Docker container. No deployment yet.

## Technical decisions
- Backend: Python and FastAPI in `backend/`. Package manager: uv (`uv add ...`, `uv run ...`).
- Database: a SQLite file in `data/`, created on first run and never committed.
- Frontend: keep the existing plain HTML/CSS/JS app. FastAPI serves it as static files. Replace localStorage with calls to the backend API.
- AI: an OpenAI-compatible chat API (OpenRouter). Read `AI_BASE_URL`, `OPENROUTER_API_KEY` and `AI_MODEL` from `.env` in the project root.
- One `Dockerfile` in the project root. `scripts/start.sh` and `scripts/stop.sh` build and run it on port 8000.

## Starting point
`frontend/` holds a working front-end-only MVP inherited from another team. It saves to localStorage and has no backend, no sign-in and no AI.

## Security rules
- Secrets live only in `.env`, which is git-ignored. Never print, log or commit them. `.env.example` lists the names with empty values.
- Store password hashes, never plain passwords. Use an HTTP-only session cookie.
- Every API route except sign-in requires a signed-in user and only touches that user's board.
- Treat AI output as untrusted input: validate every action against a schema before applying it.
- Show user text with `textContent`, never `innerHTML`.

## Coding standards
- Keep it simple. Only the features in this file. Latest stable libraries.
- When something fails, prove the root cause with evidence first, then fix that cause.
- README of at most 15 lines. IMPORTANT: no emojis anywhere.

## Working documents
All planning lives in `docs/`. Read `docs/PLAN.md` before doing anything, and follow its phases and checkpoints.
