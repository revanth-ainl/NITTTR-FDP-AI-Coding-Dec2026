# Decisions and questions

Every agent appends here. One line per entry:
`YYYY-MM-DD · agent-name · DECISION or QUESTION · text`

The human answers questions by editing the line, adding `→ ANSWER: ...`.

---
2026-12-03 · frontend-builder · DECISION · Date pickers list the browser's local today plus 6 days; the roll number is trimmed and upper-cased before sending; Book is disabled when free is 0.
2026-12-03 · frontend-builder · QUESTION · The contract has no endpoint that returns the server's "today", so if the browser date differs from the server date (or LABSLOT_TODAY), the date list can be off by a day and the API returns 400. Should the contract add one (e.g. include "today" in GET /api/periods or a GET /api/today)?
2026-12-03 · backend-builder · DECISION · server.py reads env vars LABSLOT_PORT (default 8080) and LABSLOT_DB (default data/labslot.db under the project root; parent dir is created on start); tests should set both plus LABSLOT_TODAY.
2026-12-03 · backend-builder · DECISION · Unknown /api routes and missing static files return 404 {"error": "not found"}; DELETE with missing/invalid roll_no or non-numeric id returns 404 (contract lists only 404 for DELETE).
2026-12-03 · backend-builder · DECISION · POST /api/bookings checks fields in order roll_no, lab_id, date, period (period must be a JSON integer 1-6); if a student is already booked that day, 409 "already booked on this date" takes precedence over "lab full".
2026-12-03 · backend-builder · DECISION · Summary "bookings" are sorted by period, then lab_id, then id.
2026-12-03 · test-writer · DECISION · Tests start backend/server.py per test class with LABSLOT_PORT, LABSLOT_DB (temp file) and LABSLOT_TODAY=2026-12-03; invalid JSON body, a non-object body or a missing/null field must give 400; missing roll_no on GET /api/bookings gives 400.
2026-12-03 · backend-builder · QUESTION · Security High: any pattern-valid roll_no can book, and there is no rate limit, so a script can book all seats for 7 days. Add a roster of valid roll numbers and/or a per-IP booking limit (with a new error code) to the contract?
