# Plan

Tick a box only after you have checked it works.
**Checkpoint rule:** at the end of each phase, stop, show me the evidence (test output, command output or a screenshot), and wait for my "go" before starting the next phase.

## Phase 1: Plan in detail
- [ ] Read AGENTS.md, backend/AGENTS.md and the code in frontend/.
- [ ] Expand every phase below into concrete steps, each with a success criterion. Edit this file.
- [ ] Add your questions and risks at the end of this file.

## Phase 2: Skeleton in Docker
- [ ] FastAPI returns `{"status": "ok"}` at `/api/health`.
- [ ] Dockerfile, `scripts/start.sh` and `scripts/stop.sh` work; the app answers at http://localhost:8000.

## Phase 3: Serve the existing front end
- [ ] The current board loads from http://localhost:8000/ and behaves as before.

## Phase 4: Sign-in
- [ ] Sign-in page. The user from `.env` is stored with a hashed password.
- [ ] Sign out. Anyone not signed in is sent to the sign-in page, and the API answers 401.

## Phase 5: Database and API
- [ ] Tables for users, boards, columns and cards. A new user gets the sample course board.
- [ ] API routes for the board, columns and cards, with tests.

## Phase 6: Front end uses the API
- [ ] localStorage replaced by API calls. Every existing feature still works.
- [ ] Changes survive a container restart.

## Phase 7: AI connection
- [ ] The backend can call the configured model. Manual check: it answers "What is 2 + 2?".

## Phase 8: AI that changes the board
- [ ] The AI receives the board as JSON and returns a reply plus a list of actions: create, edit, move, delete.
- [ ] Every action is validated before it is applied. Invalid actions are rejected and reported to the user.
- [ ] Tests with a fake AI cover each action type and one invalid action.

## Phase 9: Chat sidebar
- [ ] A chat sidebar on the board page. After the AI changes cards, the board refreshes.
- [ ] Without an API key, the chat says "AI is not configured" instead of failing.

## Questions and risks
(Added by the agent in Phase 1.)
