# <Project name>

## Goal
<One or two sentences: what it is, who it is for, and that it is an MVP / production / a lab exercise.>

## Requirements
- <Feature 1, specific and testable>
- <Feature 2>
- <Feature 3>
- Not now: <things the agent must not build yet>

## Technical
- Stack: <language, framework, versions, or "plain HTML/CSS/JS, no build step">
- Folders: <where code lives, e.g. `site/`, `backend/`, `tests/`>
- How to run: <exact command, e.g. `npm run dev` or "open site/index.html">
- How to test: <exact command, e.g. `npm test` or `python -m pytest`>

## Way of working
1. Write `PLAN.md` with phases and success criteria as checklists.
2. Build one phase at a time. Tick items only after checking they work.
3. Run the tests before saying a phase is done.
4. Done means: <your definition of done>.

## Coding standards
- Keep it simple. Only the features listed above.
- <Your department's style rules, written as positives: "Use …", "Name … as …">
- Treat all user input as untrusted: <validation / escaping rule for this stack>.
- Never put secrets in code. Read them from environment variables.
- README at most 10 lines.
- IMPORTANT: <the one rule the agent keeps breaking>

<!-- Keep this file under ~60 lines. It is loaded into the agent's context on every request. -->
