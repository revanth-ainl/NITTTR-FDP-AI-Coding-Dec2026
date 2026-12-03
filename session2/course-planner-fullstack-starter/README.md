# Course Planner

A Kanban board for planning a course, with an AI assistant that can answer questions and change cards.
FastAPI and SQLite backend in `backend/`, plain HTML/CSS/JS front end in `frontend/`.

## Run
1. Copy `.env.example` to `.env` and fill in the sign-in username and password and the AI settings.
2. `scripts/start.sh` builds and starts the Docker container at http://localhost:8000.
3. `scripts/stop.sh` stops it. The database stays in `data/app.db`.

Without `OPENROUTER_API_KEY` the board works and the chat says "AI is not configured".

## Test
`cd backend && uv run pytest`
