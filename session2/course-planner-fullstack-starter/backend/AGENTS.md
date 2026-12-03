# Backend rules (these add to the root AGENTS.md)

- FastAPI app in `backend/app/`, entry point `backend/app/main.py`.
- Tests use pytest in `backend/tests/` and run with `uv run pytest`.
- Every API route has at least one test, including a request without a session that must be rejected.
- Keep the database schema in one module.
- All AI calls live in one module (`backend/app/ai.py`), so tests can swap in a fake. Tests never call the real AI API.
