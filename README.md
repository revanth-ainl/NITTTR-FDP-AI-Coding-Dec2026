# NITTTR FDP: AI Coding (December 2026)

Course material for a Faculty Development Programme on building software with AI coding agents (Claude Code and similar tools).
Each session folder holds the slides, the starter projects participants work from, and backup builds for when a live demo runs slow.

| Session | Topic | Slides |
|---|---|---|
| 1 | The AI developer workspace | `session1/Session-1_AI-Developer-Workspace.pdf` |
| 2 | AGENTS.md, CLAUDE.md and custom commands | `session2/Session-2_AgentsMD-ClaudeMD-Custom-Commands.pdf` |
| 3 | Agents, sub-agents and agent teams | `session3/Session-3_Agents-SubAgents-Teams.pdf` |

## Session 1: The AI developer workspace

What one prompt can build, and where a single prompt stops being enough.

| Folder | What it is |
|---|---|
| `session1/instant-game/` | **Duel Pit**: a 3D arena shooter against a computer opponent, an animated combat droid. One `index.html` using three.js r128 from a CDN. |
| `session1/one-shot-arena/` | **Neon Arena**: the backup build for the one-shot prompt demo. Three.js from a CDN, `index.html` and `style.css`. `NOTES.md` covers how to open it, controls, the feature checklist against the prompt and presenter tips. |

Both games open by double-clicking `index.html` in Chrome and need internet access to load three.js.

## Session 2: AGENTS.md, CLAUDE.md and custom commands

How a short, precise instruction file steers an agent, and how to grow a front-end demo into a product.

| Folder | What it is |
|---|---|
| `session2/agents-md-examples/` | A fill-in `AGENTS-template.md`, a deliberately poor `bad-AGENTS.md` for participants to critique, and `critique-answer-key.md` with each problem and its fix. |
| `session2/course-board-starter/` | **Course Planner Board**: an `AGENTS.md` brief and the MVP built from it in `site/`. A localStorage Kanban board for one course (Web Technologies, CS-301) with five renamable columns, typed cards and drag and drop. Plain HTML, CSS and JavaScript; open `site/index.html`. `PLAN.md` shows the four phases, all done. |
| `session2/hierarchy-demo/` | Nested instruction files: the root `AGENTS.md` sets rules for every page, and `admin/AGENTS.md` adds rules for the admin folder only (staff banner, `guard.js` first, masked contact details). Includes the two pages generated under those rules. |
| `session2/claude-kit/` | A `CLAUDE.md` that imports `AGENTS.md` and adds two Claude Code rules, plus five custom slash commands in `.claude/commands/`: `/explain`, `/fix-bug`, `/new-feature`, `/security-review` and `/update-agents-md`. |
| `session2/course-planner-fullstack-starter/` | The board grown into a product: FastAPI and SQLite backend (uv), sign-in with a hashed password from `.env`, a board and card API with pytest tests, and an AI chat (OpenRouter) whose actions are validated before they change the board. Runs in Docker on port 8000 with `scripts/start.sh`. `docs/PLAN.md` tracks nine phases. |

To run the full-stack app, copy `.env.example` to `.env`, fill it in, then run `scripts/start.sh`. Tests: `cd backend && uv run pytest`.

## Session 3: Agents, sub-agents and agent teams

Several agents building one app in parallel, coordinating only through planning files.

| Folder | What it is |
|---|---|
| `session3/labslot-starter/` | **LabSlot**, a computer lab booking app for a CSE department, as planning files only. `planning/` holds the plan, the API contract (owned by the human), the decisions log and an architecture diagram. `.claude/agents/` defines six sub-agents: backend-builder, frontend-builder, test-writer, reviewer, security-reviewer, and second-opinion (a read-only Codex CLI review). `/doc-review` reviews a planning document. |
| `session3/demo-backups/labslot-built/` | LabSlot as built by the sub-agents in the dry run: a Python standard-library server with SQLite, student and lab in-charge pages, 36 passing `unittest` tests, and the reviewer and security reviewer reports. |
| `session3/agent-teams-kit/` | A `.claude/settings.json` that switches on the experimental agent teams feature, kept in its own folder so it does not affect the sub-agent demos. |
| `session3/setup-demos.sh` | Creates fresh demo repos under `~/fdp-demo/session3/`: `labslot`, `labslot-built` and `labslot-team`. `--reset` deletes and recreates that folder. |

To run LabSlot: `python3 backend/server.py`, then open http://localhost:8080. Tests: `python3 -m unittest discover tests`.

## Open items

- **Course Planner (full stack):** the live model check (Phase 7) and the board refresh after an AI change (Phase 9) are not ticked yet.
- **LabSlot:** the security review's High finding (seat hoarding with invented roll numbers) and its Medium findings are not fixed, and two questions in `planning/DECISIONS.md` wait for an answer.

## Conventions

- Secrets live only in `.env`, which is git-ignored. `.env.example` lists the names with empty values.
- Every project keeps its plan in a Markdown file with checkboxes that are ticked only after a check.
- Sample data only: no real names or contact details.
