# Decisions and questions

Every agent appends here. One line per entry:
`YYYY-MM-DD · agent-name · DECISION or QUESTION · text`

The human answers questions by editing the line, adding `→ ANSWER: ...`.

---
2026-12-04 · frontend-builder · DECISION · The date pickers list the browser's local today + 6 days; the server still validates every date and its error is shown to the user.
2026-12-04 · frontend-builder · DECISION · The student page trims and upper-cases the roll number before sending it; format validation is left to the server.
2026-12-04 · frontend-builder · QUESTION · The contract has no way for the front end to learn the server's "today" (or LABSLOT_TODAY). If browser and server dates differ, the picker can offer dates the server rejects. Add a `today` field (e.g. to GET /api/periods or a new GET /api/today)?
2026-12-04 · backend-builder · DECISION · Port and DB are configurable: `python3 backend/server.py --port N --db PATH`, or env vars LABSLOT_PORT / LABSLOT_DB (flag wins). Defaults 8080 and data/labslot.db. Binds 127.0.0.1. Prints "LabSlot running on http://localhost:N" once ready.
2026-12-04 · backend-builder · DECISION · POST /api/bookings checks fields in order roll_no, lab_id, date, period (400 messages "invalid roll_no", "invalid lab_id", "invalid date", "invalid period", "invalid JSON"); period must be a JSON integer 1-6. When both 409s apply, "already booked on this date" wins over "lab full".
2026-12-04 · backend-builder · DECISION · Unknown /api routes and blocked or missing static paths return 404 {"error": "not found"}. Summary bookings are sorted by lab_id, period, roll_no. created_at is server local time, YYYY-MM-DDTHH:MM:SS.
2026-12-04 · backend-builder · QUESTION · DELETE /api/bookings/{id} with a missing or malformed roll_no returns 404 (the contract lists only 404 for DELETE), not 400. Is that right?
2026-12-04 · test-writer · DECISION · tests/test_api.py starts backend/server.py once per test class via env vars LABSLOT_PORT (free port), LABSLOT_DB (temp dir) and LABSLOT_TODAY=2030-06-28 (window crosses a month end); tests skip if server.py is missing.
2026-12-04 · test-writer · DECISION · Tests also check two backend-builder decisions beyond the contract: period must be a JSON integer ("1" is 400), and "already booked on this date" wins over "lab full".
2026-12-04 · frontend-builder · DECISION · Student page accessibility: Book/Cancel buttons get aria-labels naming lab, period (and date); focus returns to the same Book button after booking (or the "My bookings" heading if it is disabled, and always after cancel); tables use aria-labelledby, scope="col"/"row", an "Action" header, and stay hidden until filled.
