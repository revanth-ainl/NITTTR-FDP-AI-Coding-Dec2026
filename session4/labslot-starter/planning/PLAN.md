# LabSlot: computer lab booking

## Vision
Students of a CSE department book a seat in a computer lab for one period. The lab in-charge sees how full each lab is.
LabSlot is built by several coding agents working in parallel. They coordinate only through the files in `planning/`.

## Users and features
**Student** (identified by roll number, e.g. `CS2026001`; no password in the MVP)
- Choose a date: today or any of the next 6 days.
- See every lab and period with the number of free seats.
- Book one seat. At most one booking per student per day.
- See and cancel their own bookings.

**Lab in-charge** (page `incharge.html`; no sign-in in the MVP)
- For a chosen date: utilisation per lab, and the list of all bookings.

## Data
- Labs (seeded): Lab A, 30 seats; Lab B, 24 seats; Lab C, 20 seats.
- Periods: 1 = 09:00–10:00, 2 = 10:00–11:00, 3 = 11:15–12:15, 4 = 12:15–13:15, 5 = 14:00–15:00, 6 = 15:00–16:00.
- Booking: id, roll_no, lab_id, date, period, created_at.

## Architecture
- **Python 3 standard library only** (`http.server`, `sqlite3`, `json`, `unittest`). No third-party packages, no npm.
- `backend/server.py` serves the API under `/api` and the files in `frontend/` as static files, on port 8080. The SQLite file is `data/labslot.db`, created on start.
- `frontend/`: `index.html` (student), `incharge.html`, `app.js`, `incharge.js`, `styles.css`. Plain JavaScript using `fetch`.
- `tests/`: `unittest` tests that start the server on a free port with a temporary database and test every endpoint and rule. Run with `python3 -m unittest discover tests`.
- Run the app: `python3 backend/server.py`, then open http://localhost:8080.

## Boundaries and ownership
| Area | Owner | May write |
|---|---|---|
| API contract | **Human only** | `planning/CONTRACT.md` |
| Back end | backend-builder | `backend/` |
| Front end | frontend-builder | `frontend/` |
| Tests | test-writer | `tests/` |
| Reviews | reviewer, security-reviewer | `planning/REVIEW.md`, `planning/SECURITY-REVIEW.md` |
| Decisions log | every agent | append to `planning/DECISIONS.md` |

## Coordination rules
1. Read `planning/CONTRACT.md` before writing any code. The contract is the only agreement between areas.
2. Write only inside your own area.
3. If the contract seems wrong or incomplete, do not work around it. Add a question to `planning/DECISIONS.md` and continue with the contract as written.
4. Record any decision another agent needs to know in `planning/DECISIONS.md`: date, agent name, one line.
5. Done means: all tests pass, and every High finding in the reviews is fixed.

## Look and feel
White background, near-black text, light grey borders, one accent colour (#1F6FEB). System fonts. Easy to read on a projector.

## Coding standards
- Keep it simple: the least code that meets the contract. No extra features.
- Show user text with `textContent`, never `innerHTML`. Use parameterised SQL only.
- Comments only where the code is not obvious. README at most 15 lines. IMPORTANT: no emojis.
