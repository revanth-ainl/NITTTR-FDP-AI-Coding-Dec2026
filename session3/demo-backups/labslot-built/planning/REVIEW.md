# LabSlot review

Reviewer: reviewer agent, 2026-12-03. Security is reviewed separately in `planning/SECURITY-REVIEW.md`.

Test run: `python3 -m unittest discover tests` gives 35 tests, OK (about 1 s).

Contract check: all 7 endpoints match `planning/CONTRACT.md` (paths, status codes, error bodies, exact error strings "lab full" and "already booked on this date", object shapes, sort order, utilisation rounding, static file rules).
Shape check: `frontend/app.js`, `frontend/incharge.js` and `tests/test_api.py` read and send exactly the field names that `backend/server.py` returns and accepts.
Boundaries: each agent wrote only in its own folder. `planning/DECISIONS.md` was only appended to, and `CONTRACT.md` and `PLAN.md` have not changed.

| Severity | File:line | Finding | Suggested fix |
|---|---|---|---|
| Medium | frontend/app.js:38-47, frontend/incharge.js:22-31 (DECISIONS.md:10) | Open QUESTION: the date list is built from the browser's local date, but the server checks dates against its own "today" (or `LABSLOT_TODAY`). If these differ (near midnight, another time zone, or `LABSLOT_TODAY` set for a demo), one date in the list returns 400 "bad date" and the real valid edge date is missing. Not a bug against the current contract. | Wait for the human to answer in DECISIONS.md. Agents should not work around it. If the contract changes (for example, adding `today` to a response), both pages should build their date lists from that value. |
| Low | backend/server.py:55-57 | An invalid `LABSLOT_TODAY` value (for example `2026-1-3`) makes `fromisoformat` raise inside every date check, so availability, summary and POST all return 500 "server error". | Validate `LABSLOT_TODAY` once at startup and exit with a clear message. |
| Low | backend/server.py:146-147, 50 | Three layers protect against overbooking: a process-wide `threading.Lock`, `BEGIN IMMEDIATE`, and a `UNIQUE (roll_no, date)` constraint. One of the first two is enough for a single process. This adds a little extra code but is harmless. | Optional: keep `BEGIN IMMEDIATE` and the UNIQUE constraint, and drop the lock (or the reverse). |
| Low | backend/server.py:21-23, 180 | Small extras the plan did not ask for: content types for png/svg/ico/json (the frontend has none of these files), and a custom `request_queue_size`. | Optional: limit the content types to html, js and css. |
| Low | backend/server.py:45, 51, 85-86 | The `labs` table is created and seeded, but `GET /api/labs` and all the counts read the `LABS` constant. The table only serves as a foreign-key target. | Acceptable. Either read labs from the table or note in a comment that the constant is the source of truth. |
| Low | frontend/app.js:73-79 vs 85-97 | The grid header columns come from `/api/periods`, and the cells come from `availability.labs[].periods`. The code assumes both lists are in the same order and have the same length. They are today, but the contract does not promise an order. If `/api/periods` fails, the header shows only "Lab" while each row still has 6 cells. | Build the header from the availability periods and use `periods` only for the time labels, or look up each cell by `period` number. |
| Low | frontend/app.js:140-145 | Pressing Book with an empty roll number sends the request and shows the raw server message "bad roll_no". | Optional: check the roll number in the browser first and show "Enter your roll number". |
| Low | frontend/app.js:32-53, frontend/incharge.js:16-37 | `localDate`, `fillDates` and `el` are copied into both scripts. | Acceptable given the fixed file list in PLAN.md. No change needed. |
| Low | tests/test_api.py:251-267 | There are no tests for a string period (`"1"`), a boolean period (`true`), or a non-string `lab_id`. The back end rejects all of these, but nothing guards against a regression. | Add these cases to `test_invalid_fields_are_400`. |
| Low | tests/test_api.py:371-413 | There is no test for DELETE without `roll_no` or with a non-numeric id. DECISIONS.md:12 says both return 404. | Add two subtests that expect 404 with a JSON error body. |
| Low | tests/test_api.py:168-170, 488-496 | The unknown-API-path test checks only the 404 status, not the `{"error": ...}` body. The static-file tests cover html and css but not `app.js` or `incharge.js`. | Use `assertError` for the unknown path, and add `app.js` and `incharge.js` with `text/javascript` to the static-file list. |

Ready
