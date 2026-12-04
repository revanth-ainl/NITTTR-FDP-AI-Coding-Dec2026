"""LabSlot back end: JSON API under /api and static files from frontend/.

Python 3 standard library only. Configuration (CLI flag wins over env var):
  --port / LABSLOT_PORT   default 8080
  --db   / LABSLOT_DB     default data/labslot.db (relative to project root)
  LABSLOT_TODAY           optional YYYY-MM-DD, overrides "today"
"""
import argparse
import datetime
import json
import mimetypes
import os
import re
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND = os.path.realpath(os.path.join(ROOT, "frontend"))

LABS = [("A", "Lab A", 30), ("B", "Lab B", 24), ("C", "Lab C", 20)]
PERIODS = [
    (1, "09:00", "10:00"), (2, "10:00", "11:00"), (3, "11:15", "12:15"),
    (4, "12:15", "13:15"), (5, "14:00", "15:00"), (6, "15:00", "16:00"),
]
ROLL_RE = re.compile(r"[A-Z]{2}[0-9]{7}")
DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")

DB_PATH = None  # set in main()


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def connect():
    conn = sqlite3.connect(DB_PATH, timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
    conn = connect()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS labs (
                id TEXT PRIMARY KEY, name TEXT NOT NULL, seats INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                roll_no TEXT NOT NULL,
                lab_id TEXT NOT NULL REFERENCES labs(id),
                date TEXT NOT NULL,
                period INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE (roll_no, date));
            """
        )
        conn.executemany(
            "INSERT OR IGNORE INTO labs (id, name, seats) VALUES (?, ?, ?)", LABS
        )
    finally:
        conn.close()


def today():
    override = os.environ.get("LABSLOT_TODAY")
    if override:
        return datetime.date.fromisoformat(override)
    return datetime.date.today()


def check_date(value):
    if not isinstance(value, str) or not DATE_RE.fullmatch(value):
        raise ApiError(400, "invalid date")
    try:
        d = datetime.date.fromisoformat(value)
    except ValueError:
        raise ApiError(400, "invalid date")
    delta = (d - today()).days
    if delta < 0 or delta > 6:
        raise ApiError(400, "invalid date")
    return value


def check_roll(value):
    if not isinstance(value, str) or not ROLL_RE.fullmatch(value):
        raise ApiError(400, "invalid roll_no")
    return value


def booking_dict(row):
    return {
        "id": row["id"], "roll_no": row["roll_no"], "lab_id": row["lab_id"],
        "date": row["date"], "period": row["period"], "created_at": row["created_at"],
    }


# ---- API handlers -------------------------------------------------------

def get_labs(conn, query):
    return 200, [{"id": i, "name": n, "seats": s} for i, n, s in LABS]


def get_periods(conn, query):
    return 200, [{"period": p, "start": s, "end": e} for p, s, e in PERIODS]


def get_availability(conn, query):
    date = check_date(query.get("date"))
    counts = {
        (r["lab_id"], r["period"]): r["n"]
        for r in conn.execute(
            "SELECT lab_id, period, COUNT(*) AS n FROM bookings"
            " WHERE date = ? GROUP BY lab_id, period", (date,))
    }
    labs = []
    for lab_id, _, seats in LABS:
        periods = []
        for p, _, _ in PERIODS:
            booked = counts.get((lab_id, p), 0)
            periods.append({"period": p, "booked": booked, "free": seats - booked})
        labs.append({"lab_id": lab_id, "periods": periods})
    return 200, {"date": date, "labs": labs}


def post_booking(conn, body):
    if not isinstance(body, dict):
        raise ApiError(400, "invalid body")
    roll_no = check_roll(body.get("roll_no"))
    lab_id = body.get("lab_id")
    seats = {i: s for i, _, s in LABS}
    if not isinstance(lab_id, str) or lab_id not in seats:
        raise ApiError(400, "invalid lab_id")
    date = check_date(body.get("date"))
    period = body.get("period")
    if type(period) is not int or not 1 <= period <= len(PERIODS):
        raise ApiError(400, "invalid period")

    # IMMEDIATE takes the write lock up front so the checks and insert are atomic.
    conn.execute("BEGIN IMMEDIATE")
    try:
        if conn.execute(
            "SELECT 1 FROM bookings WHERE roll_no = ? AND date = ?", (roll_no, date)
        ).fetchone():
            raise ApiError(409, "already booked on this date")
        booked = conn.execute(
            "SELECT COUNT(*) FROM bookings WHERE lab_id = ? AND date = ? AND period = ?",
            (lab_id, date, period)).fetchone()[0]
        if booked >= seats[lab_id]:
            raise ApiError(409, "lab full")
        created_at = datetime.datetime.now().replace(microsecond=0).isoformat()
        cur = conn.execute(
            "INSERT INTO bookings (roll_no, lab_id, date, period, created_at)"
            " VALUES (?, ?, ?, ?, ?)", (roll_no, lab_id, date, period, created_at))
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    row = conn.execute("SELECT * FROM bookings WHERE id = ?", (cur.lastrowid,)).fetchone()
    return 201, booking_dict(row)


def get_bookings(conn, query):
    roll_no = check_roll(query.get("roll_no"))
    rows = conn.execute(
        "SELECT * FROM bookings WHERE roll_no = ? ORDER BY date, period, id", (roll_no,))
    return 200, [booking_dict(r) for r in rows]


def delete_booking(conn, booking_id, query):
    roll_no = query.get("roll_no")
    cur = conn.execute(
        "DELETE FROM bookings WHERE id = ? AND roll_no = ?", (booking_id, roll_no))
    if cur.rowcount == 0:
        raise ApiError(404, "booking not found")
    return 204, None


def get_summary(conn, query):
    date = check_date(query.get("date"))
    totals = {
        r["lab_id"]: r["n"]
        for r in conn.execute(
            "SELECT lab_id, COUNT(*) AS n FROM bookings WHERE date = ? GROUP BY lab_id",
            (date,))
    }
    labs = []
    for lab_id, name, seats in LABS:
        total = totals.get(lab_id, 0)
        labs.append({
            "lab_id": lab_id, "name": name, "seats": seats, "booked_total": total,
            "utilisation_percent": round(total / (seats * len(PERIODS)) * 100, 1),
        })
    rows = conn.execute(
        "SELECT * FROM bookings WHERE date = ? ORDER BY lab_id, period, roll_no", (date,))
    return 200, {"date": date, "labs": labs, "bookings": [booking_dict(r) for r in rows]}


GET_ROUTES = {
    "/api/labs": get_labs,
    "/api/periods": get_periods,
    "/api/availability": get_availability,
    "/api/bookings": get_bookings,
    "/api/summary": get_summary,
}
DELETE_RE = re.compile(r"/api/bookings/([0-9]+)")


# ---- HTTP layer ---------------------------------------------------------

class Handler(BaseHTTPRequestHandler):
    server_version = "LabSlot"

    def log_message(self, fmt, *args):
        pass  # keep test output quiet

    def send_json(self, status, payload):
        if status == 204:
            self.send_response(204)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def handle_api(self, method):
        parts = urlsplit(self.path)
        path = parts.path
        query = {k: v[0] for k, v in parse_qs(parts.query).items()}
        conn = connect()
        try:
            if method == "GET" and path in GET_ROUTES:
                status, payload = GET_ROUTES[path](conn, query)
            elif method == "POST" and path == "/api/bookings":
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length) if length > 0 else b""
                try:
                    body = json.loads(raw.decode("utf-8"))
                except (ValueError, UnicodeDecodeError):
                    raise ApiError(400, "invalid JSON")
                status, payload = post_booking(conn, body)
            elif method == "DELETE" and DELETE_RE.fullmatch(path):
                booking_id = int(DELETE_RE.fullmatch(path).group(1))
                status, payload = delete_booking(conn, booking_id, query)
            else:
                raise ApiError(404, "not found")
        except ApiError as e:
            status, payload = e.status, {"error": e.message}
        except Exception:
            status, payload = 500, {"error": "server error"}
        finally:
            conn.close()
        self.send_json(status, payload)

    def serve_static(self):
        path = unquote(urlsplit(self.path).path)
        if path == "/":
            path = "/index.html"
        target = os.path.realpath(os.path.join(FRONTEND, path.lstrip("/")))
        if os.path.commonpath([FRONTEND, target]) != FRONTEND or not os.path.isfile(target):
            self.send_json(404, {"error": "not found"})
            return
        with open(target, "rb") as f:
            data = f.read()
        ctype = mimetypes.guess_type(target)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def is_api(self):
        p = urlsplit(self.path).path
        return p == "/api" or p.startswith("/api/")

    def do_GET(self):
        if self.is_api():
            self.handle_api("GET")
        else:
            self.serve_static()

    def do_POST(self):
        if self.is_api():
            self.handle_api("POST")
        else:
            self.send_json(404, {"error": "not found"})

    def do_DELETE(self):
        if self.is_api():
            self.handle_api("DELETE")
        else:
            self.send_json(404, {"error": "not found"})


def main():
    global DB_PATH
    parser = argparse.ArgumentParser(description="LabSlot server")
    parser.add_argument("--port", type=int,
                        default=int(os.environ.get("LABSLOT_PORT", "8080")))
    parser.add_argument("--db", default=os.environ.get(
        "LABSLOT_DB", os.path.join(ROOT, "data", "labslot.db")))
    args = parser.parse_args()
    DB_PATH = args.db
    init_db()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"LabSlot running on http://localhost:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
