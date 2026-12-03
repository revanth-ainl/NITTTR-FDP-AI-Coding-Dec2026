"""LabSlot server: JSON API under /api and static files from frontend/."""
import datetime
import json
import os
import re
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND = os.path.realpath(os.path.join(ROOT, "frontend"))
PORT = int(os.environ.get("LABSLOT_PORT", "8080"))
DB_PATH = os.environ.get("LABSLOT_DB") or os.path.join(ROOT, "data", "labslot.db")

LABS = [("A", "Lab A", 30), ("B", "Lab B", 24), ("C", "Lab C", 20)]
PERIODS = [(1, "09:00", "10:00"), (2, "10:00", "11:00"), (3, "11:15", "12:15"),
           (4, "12:15", "13:15"), (5, "14:00", "15:00"), (6, "15:00", "16:00")]
# Always use fullmatch: "$" with match() would accept a trailing newline.
ROLL_RE = re.compile(r"[A-Z]{2}[0-9]{7}")
DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
ID_RE = re.compile(r"[0-9]{1,9}")
CONTENT_TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
                 ".css": "text/css; charset=utf-8", ".png": "image/png", ".svg": "image/svg+xml",
                 ".ico": "image/x-icon", ".json": "application/json"}

# Serialises the check-then-insert for bookings so concurrent requests cannot overbook.
BOOKING_LOCK = threading.Lock()


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def connect():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
    with connect() as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS labs (id TEXT PRIMARY KEY, name TEXT NOT NULL, seats INTEGER NOT NULL)")
        conn.execute("""CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roll_no TEXT NOT NULL, lab_id TEXT NOT NULL REFERENCES labs(id),
            date TEXT NOT NULL, period INTEGER NOT NULL, created_at TEXT NOT NULL,
            UNIQUE (roll_no, date))""")
        conn.executemany("INSERT OR IGNORE INTO labs (id, name, seats) VALUES (?, ?, ?)", LABS)
    conn.close()


def today():
    value = os.environ.get("LABSLOT_TODAY")
    return datetime.date.fromisoformat(value) if value else datetime.date.today()


def valid_date(value):
    if not isinstance(value, str) or not DATE_RE.fullmatch(value):
        return False
    try:
        d = datetime.date.fromisoformat(value)
    except ValueError:
        return False
    start = today()
    return start <= d <= start + datetime.timedelta(days=6)


def valid_roll(value):
    return isinstance(value, str) and ROLL_RE.fullmatch(value) is not None


def booking_dict(row):
    return {k: row[k] for k in ("id", "roll_no", "lab_id", "date", "period", "created_at")}


def counts_for(conn, date):
    rows = conn.execute("SELECT lab_id, period, COUNT(*) AS n FROM bookings WHERE date = ? GROUP BY lab_id, period",
                        (date,)).fetchall()
    return {(r["lab_id"], r["period"]): r["n"] for r in rows}


def get_labs(query, conn):
    return 200, [{"id": i, "name": n, "seats": s} for i, n, s in LABS]


def get_periods(query, conn):
    return 200, [{"period": p, "start": s, "end": e} for p, s, e in PERIODS]


def require_date(query):
    date = query.get("date", [None])[0]
    if not valid_date(date):
        raise ApiError(400, "bad date")
    return date


def get_availability(query, conn):
    date = require_date(query)
    counts = counts_for(conn, date)
    labs = []
    for lab_id, _, seats in LABS:
        periods = []
        for p, _, _ in PERIODS:
            booked = counts.get((lab_id, p), 0)
            periods.append({"period": p, "booked": booked, "free": seats - booked})
        labs.append({"lab_id": lab_id, "periods": periods})
    return 200, {"date": date, "labs": labs}


def get_bookings(query, conn):
    roll_no = query.get("roll_no", [None])[0]
    if not valid_roll(roll_no):
        raise ApiError(400, "bad roll_no")
    rows = conn.execute("SELECT * FROM bookings WHERE roll_no = ? ORDER BY date, period", (roll_no,)).fetchall()
    return 200, [booking_dict(r) for r in rows]


def get_summary(query, conn):
    date = require_date(query)
    counts = counts_for(conn, date)
    labs = []
    for lab_id, name, seats in LABS:
        total = sum(counts.get((lab_id, p), 0) for p, _, _ in PERIODS)
        labs.append({"lab_id": lab_id, "name": name, "seats": seats, "booked_total": total,
                     "utilisation_percent": round(total / (seats * len(PERIODS)) * 100, 1)})
    rows = conn.execute("SELECT * FROM bookings WHERE date = ? ORDER BY period, lab_id, id", (date,)).fetchall()
    return 200, {"date": date, "labs": labs, "bookings": [booking_dict(r) for r in rows]}


def post_booking(body, conn):
    if not isinstance(body, dict):
        raise ApiError(400, "body must be a JSON object")
    roll_no, lab_id, date, period = (body.get(k) for k in ("roll_no", "lab_id", "date", "period"))
    if not valid_roll(roll_no):
        raise ApiError(400, "bad roll_no")
    seats = {i: s for i, _, s in LABS}
    if not isinstance(lab_id, str) or lab_id not in seats:
        raise ApiError(400, "bad lab_id")
    if not valid_date(date):
        raise ApiError(400, "bad date")
    if isinstance(period, bool) or not isinstance(period, int) or not 1 <= period <= len(PERIODS):
        raise ApiError(400, "bad period")
    with BOOKING_LOCK:
        conn.execute("BEGIN IMMEDIATE")
        try:
            if conn.execute("SELECT 1 FROM bookings WHERE roll_no = ? AND date = ?", (roll_no, date)).fetchone():
                raise ApiError(409, "already booked on this date")
            booked = conn.execute("SELECT COUNT(*) FROM bookings WHERE lab_id = ? AND date = ? AND period = ?",
                                  (lab_id, date, period)).fetchone()[0]
            if booked >= seats[lab_id]:
                raise ApiError(409, "lab full")
            created_at = datetime.datetime.now().isoformat(timespec="seconds")
            cur = conn.execute("INSERT INTO bookings (roll_no, lab_id, date, period, created_at) VALUES (?, ?, ?, ?, ?)",
                               (roll_no, lab_id, date, period, created_at))
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    row = conn.execute("SELECT * FROM bookings WHERE id = ?", (cur.lastrowid,)).fetchone()
    return 201, booking_dict(row)


def delete_booking(booking_id, query, conn):
    roll_no = query.get("roll_no", [None])[0]
    if not ID_RE.fullmatch(booking_id) or not valid_roll(roll_no):
        raise ApiError(404, "booking not found")
    with BOOKING_LOCK:
        cur = conn.execute("DELETE FROM bookings WHERE id = ? AND roll_no = ?", (int(booking_id), roll_no))
        conn.commit()
    if cur.rowcount == 0:
        raise ApiError(404, "booking not found")
    return 204, None


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 128  # default of 5 resets connections under bursts


GET_ROUTES = {"/api/labs": get_labs, "/api/periods": get_periods, "/api/availability": get_availability,
              "/api/bookings": get_bookings, "/api/summary": get_summary}


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, data):
        body = b"" if data is None else json.dumps(data).encode("utf-8")
        self.send_response(status)
        if data is not None:
            self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def handle_api(self, method):
        url = urlparse(self.path)
        query = parse_qs(url.query)
        conn = connect()
        conn.isolation_level = None  # explicit transactions only
        try:
            if method == "GET" and url.path in GET_ROUTES:
                status, data = GET_ROUTES[url.path](query, conn)
            elif method == "POST" and url.path == "/api/bookings":
                status, data = post_booking(self.read_json(), conn)
            elif method == "DELETE" and url.path.startswith("/api/bookings/"):
                status, data = delete_booking(url.path[len("/api/bookings/"):], query, conn)
            else:
                raise ApiError(404, "not found")
        except ApiError as e:
            status, data = e.status, {"error": e.message}
        except Exception:
            status, data = 500, {"error": "server error"}
        finally:
            conn.close()
        self.send_json(status, data)

    def read_json(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
            return json.loads(self.rfile.read(length) or b"null")
        except (ValueError, UnicodeDecodeError):
            raise ApiError(400, "invalid JSON")

    def serve_static(self):
        path = unquote(urlparse(self.path).path)
        if path == "/":
            path = "/index.html"
        target = os.path.realpath(os.path.join(FRONTEND, path.lstrip("/")))
        if os.path.commonpath([target, FRONTEND]) != FRONTEND or not os.path.isfile(target):
            self.send_json(404, {"error": "not found"})
            return
        with open(target, "rb") as f:
            body = f.read()
        self.send_response(200)
        self.send_header("Content-Type", CONTENT_TYPES.get(os.path.splitext(target)[1], "application/octet-stream"))
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def is_api(self):
        p = urlparse(self.path).path
        return p == "/api" or p.startswith("/api/")

    def do_GET(self):
        if self.is_api():
            self.handle_api("GET")
        else:
            self.serve_static()

    def do_POST(self):
        self.handle_api("POST" if self.is_api() else "-")

    def do_DELETE(self):
        self.handle_api("DELETE" if self.is_api() else "-")


def check_today_env():
    value = os.environ.get("LABSLOT_TODAY")
    if value is None:
        return
    try:
        if not DATE_RE.fullmatch(value):
            raise ValueError
        datetime.date.fromisoformat(value)
    except ValueError:
        raise SystemExit(f"LABSLOT_TODAY must be a date in YYYY-MM-DD format, got {value!r}")


def main():
    check_today_env()
    init_db()
    server = Server(("", PORT), Handler)
    print(f"LabSlot on http://localhost:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    server.server_close()


if __name__ == "__main__":
    main()
