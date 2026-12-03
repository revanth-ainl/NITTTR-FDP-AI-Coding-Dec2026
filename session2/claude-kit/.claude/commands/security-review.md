---
description: Review the project for security problems without changing anything
---
Review this project for security problems. Do not change any files.

Files changed since the last commit:
!`git status --short || true`

Check for:
- Text from the user displayed with innerHTML or similar without escaping (cross-site scripting)
- Passwords, API keys or other secrets in code, config or docs
- Personal data (names, phone numbers, emails) stored or shown when it is not needed
- Data read from localStorage, the URL or forms and used without validation

Report a table: Severity (High / Medium / Low) | File:line | Problem | Suggested fix.
End with exactly one line: "Safe to commit" or "Fix before commit".
