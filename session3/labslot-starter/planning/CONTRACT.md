# LabSlot API contract

Owned by the human. Agents read it; they propose changes in `planning/DECISIONS.md`.

## General
- Base path `/api`. Requests and responses are JSON (`Content-Type: application/json`).
- Every error response is `{"error": "<short message>"}` with the status code below.
- Dates are `YYYY-MM-DD`. "Today" is the server's local date, unless the environment variable `LABSLOT_TODAY` is set (tests use this).
- A valid date is today or one of the next 6 days. Anything else returns 400.
- `roll_no` must match `^[A-Z]{2}[0-9]{7}$` (e.g. `CS2026001`), otherwise 400.

## Objects
Lab: `{"id": "A", "name": "Lab A", "seats": 30}`
Period: `{"period": 1, "start": "09:00", "end": "10:00"}`
Booking: `{"id": 1, "roll_no": "CS2026001", "lab_id": "A", "date": "2026-12-03", "period": 2, "created_at": "2026-12-01T10:15:00"}`

## Endpoints
| Method and path | Success | Errors |
|---|---|---|
| `GET /api/labs` | 200, list of Lab | — |
| `GET /api/periods` | 200, list of Period | — |
| `GET /api/availability?date=D` | 200, `{"date": D, "labs": [{"lab_id": "A", "periods": [{"period": 1, "booked": 3, "free": 27}, ...]}, ...]}` | 400 bad date |
| `POST /api/bookings` with body `{"roll_no", "lab_id", "date", "period"}` | 201, the Booking | 400 invalid field; 409 `{"error": "lab full"}`; 409 `{"error": "already booked on this date"}` |
| `GET /api/bookings?roll_no=R` | 200, list of that student's Bookings, sorted by date then period | 400 bad roll_no |
| `DELETE /api/bookings/{id}?roll_no=R` | 204, no body | 404 if no such booking **or** it belongs to another roll_no |
| `GET /api/summary?date=D` | 200, `{"date": D, "labs": [{"lab_id", "name", "seats", "booked_total", "utilisation_percent"}], "bookings": [Booking, ...]}` | 400 bad date |

`utilisation_percent` = booked_total / (seats × 6) × 100, rounded to 1 decimal place.

## Static files
`GET /` returns `frontend/index.html`. Other paths are served from `frontend/`. Paths that try to leave `frontend/` return 404.
