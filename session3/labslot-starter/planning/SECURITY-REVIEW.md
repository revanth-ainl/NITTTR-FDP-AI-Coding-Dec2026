# LabSlot security review

Reviewer: security-reviewer, 2026-12-03. Scope: `backend/server.py`, `frontend/*`, against `planning/CONTRACT.md` and `planning/PLAN.md`.
No code was changed.

Accepted MVP risks (by design, per PLAN.md): students have no password and the in-charge page has no sign-in. These are listed below as "Accepted" and are not counted as High unless the code makes them worse than the design requires.

## Clean areas
- SQL injection: none. Every query in `server.py` uses `?` parameters; no SQL is built with string formatting.
- XSS: none. `app.js` and `incharge.js` write all server data with `textContent` (helper `el()`); no `innerHTML`, no inline scripts or handlers in the HTML.
- Path traversal: `serve_static` (server.py:226-240) resolves with `os.path.realpath` and checks `os.path.commonpath` against `frontend/`, after URL-decoding. `../`, `%2e%2e/` and symlinks out of `frontend/` all return 404. Correct.
- Overbooking races: the check-then-insert is under a lock and `BEGIN IMMEDIATE` (server.py:146-161).
- Errors: unexpected exceptions return a generic 500 with no stack trace (server.py:213-214).

## Findings

| Severity | File:line | Risk | Fix |
|---|---|---|---|
| High | backend/server.py:19, 133-163 | Seat hoarding. Any string matching `^[A-Z]{2}[0-9]{7}$` is accepted as a student, and there is no rate limit. A short script can invent roll numbers (`ZZ0000001`, `ZZ0000002`, ...) and fill every seat: 74 seats x 6 periods x 7 days = 3,108 requests locks the whole department out for a week. This goes beyond "no password": the attacker does not even need real classmates' roll numbers. | Accept only roll numbers from a seeded roster of enrolled students (table or file loaded at start; unknown roll -> 400). Add a simple per-client-IP limit on POST /api/bookings (e.g. 5 per minute). Needs a contract change: raise as a QUESTION in DECISIONS.md. |
| Medium | backend/server.py:19-20, 61, 72 | Regex uses `$`, which in Python also matches before a trailing newline. `"CS2026001\n"` passes `valid_roll` and is stored as a different value from `"CS2026001"`, so the same student gets a second booking on the same day (bypasses the one-per-day rule; UNIQUE(roll_no, date) sees two different strings). The same `$` weakness is in `DATE_RE`; whether it is exploitable there depends on `date.fromisoformat`, but the check should not rely on it. Violates the contract's `roll_no` rule. | Use `ROLL_RE.fullmatch(value)` and `DATE_RE.fullmatch(value)` (or end the patterns with `\Z`). Add a test that `"CS2026001\n"` returns 400. |
| Medium (Accepted MVP, aggravated) | backend/server.py:121-130, 166-175; frontend/incharge.js:74-77 | Any student can cancel another student's booking. DELETE only needs the booking id and the roll number, and the public `/api/summary` (and incharge.html) lists both for every booking. Ids are also sequential and roll numbers predictable. The ownership check itself (`WHERE id = ? AND roll_no = ?`) is correct; the problem is that the "secret" is published. | Short term: drop `id` from the summary bookings list (the in-charge page does not need it). Better: return a random cancel token only in the POST 201 response and require it for DELETE. Both are contract changes: raise as a QUESTION. |
| Medium (Accepted MVP) | backend/server.py:113-118, 121-130 | Personal data exposure. `GET /api/bookings?roll_no=R` shows any student's bookings to anyone, and `/api/summary` shows every roll number with lab, period and time booked to anyone who opens incharge.html. Lets one student track where a classmate will be. | When sign-in is added, restrict `/api/summary` to the in-charge. Until then, keep the server on the campus network only (see Low item on binding). |
| Low | frontend/incharge.js:74-76 | The in-charge page shows booking ID and exact "Booked at" timestamp, which the in-charge does not need for utilisation and which helps the cancellation abuse above. | Show roll number, lab and period only. |
| Low | backend/server.py:219-224 | `Content-Length` is trusted. A huge value makes the server try to read that many bytes into memory; a negative value makes `rfile.read(-1)` wait until the client closes, tying up a thread. | Reject `Content-Length` below 0 or above a small cap (e.g. 10 KB) with 400 (or 413). |
| Low | backend/server.py:178-180, 187 | No socket timeout and unlimited threads: slow clients that never finish a request (slowloris) each hold a thread forever. | Set `timeout = 10` on `Handler` (BaseHTTPRequestHandler honours it). |
| Low | backend/server.py:168, 171 | `str.isdigit()` accepts non-ASCII digits (e.g. `²`, sent as a raw byte in the request line) and very long numbers; `int()` or SQLite then raises and the client gets 500 instead of the contract's 404. | Validate the id with `re.fullmatch(r"[0-9]{1,9}", booking_id)`. |
| Low | backend/server.py:205-206, 219-222 | POST does not check `Content-Type: application/json`. Another website can submit a cross-site form (`text/plain` body containing JSON) and create bookings from a visitor's browser. Impact is small because there is no login to hijack, but it is a free way to hoard seats from other people's machines. | Return 400 unless `Content-Type` starts with `application/json`; browsers then force a CORS preflight, which this server does not answer. |
| Low | backend/server.py:261 | Binds to all interfaces (`""`), so the app and its roll-number data are reachable from any network the machine is on. | Bind to `127.0.0.1` by default, or document that it must run only on the campus LAN. |
| Low | backend/server.py:187-240 | No security headers. Missing `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` / `Content-Security-Policy: default-src 'self'`. Low risk today because there is no XSS, but cheap defence in depth. | Send these three headers on every response. |
| Info | backend/server.py:187 (default `log_message`) | Request lines, including `?roll_no=...`, are logged to stderr. Acceptable for an MVP; be aware logs hold personal data. | No action now. |

## The three most important fixes, in plain language

1. **Stop one person from booking every seat.** Right now the system believes any made-up roll number, so a student with a tiny script could book all 444 seats for every day of the week and nobody else could book. Give the server the list of real roll numbers in the department and refuse anything not on it, and limit how many bookings one computer can make per minute.

2. **Close the "add a hidden newline" loophole.** The roll number check can be fooled by adding an invisible line-break to the end of a roll number. The server then thinks it is a different student, so the same student can hold two seats on the same day. This is a one-word code fix (`fullmatch` instead of `match`) plus a test.

3. **Stop publishing what is needed to cancel someone else's booking.** To cancel a booking you only need its number and the student's roll number, and the in-charge page, which anyone can open, shows both for every booking. A student could cancel a classmate's seat as a prank. Remove the booking number from the in-charge list now, and later give each booker a private cancel code that only they receive.
