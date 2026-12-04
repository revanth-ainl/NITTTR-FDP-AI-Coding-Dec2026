# cse-dept-toolkit (Claude Code plugin, FDP demo)

| Part | What it adds | Invoke |
|---|---|---|
| Skill | `exam-paper-setter`: OBE question papers with CO + Bloom's level, checked by a script | ask for a question paper, or `/cse-dept-toolkit:exam-paper-setter` |
| Skill | `fix-bug`: reproduce, root cause, fix, prove | `/cse-dept-toolkit:fix-bug <what is wrong>` |
| Agent | `code-reviewer`: read-only review of recent changes | "use the code-reviewer agent" |
| Agent | `security-reviewer`: read-only security review (incl. DPDP Act) | "use the security-reviewer agent" |
| Hook | `guard.py`: blocks reading or changing secret files (.env, keys) and paths listed in `.claude/protected-paths.txt` | automatic |

Install from the marketplace folder:
    claude plugin marketplace add ./fdp-marketplace
    claude plugin install cse-dept-toolkit@nitttr-fdp
Try without installing:  claude --plugin-dir ./fdp-marketplace/plugins/cse-dept-toolkit
