"""Contract tests for the LabSlot API (planning/CONTRACT.md).

Each test class starts backend/server.py on a free port with its own
temporary database and a fixed LABSLOT_TODAY. Tests stay independent by
using their own roll numbers and their own (date, lab, period) slots.

Slot plan (TODAY = 2026-12-03, valid dates 12-03 .. 12-09):
  12-03  create / delete / list tests, various labs and periods
  12-04  lab full test: Lab C period 3 only
  12-05  "already booked on this date" test
  12-06  availability delta test: Lab B period 4 only
  12-08  summary bookings test
  12-09  utilisation test (no other test books on this date)
"""

import http.client
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER = os.path.join(ROOT, "backend", "server.py")
FRONTEND = os.path.join(ROOT, "frontend")

TODAY = "2026-12-03"
YESTERDAY = "2026-12-02"
LAST_VALID = "2026-12-09"
TOO_FAR = "2026-12-10"

LABS = [
    {"id": "A", "name": "Lab A", "seats": 30},
    {"id": "B", "name": "Lab B", "seats": 24},
    {"id": "C", "name": "Lab C", "seats": 20},
]
SEATS = {lab["id"]: lab["seats"] for lab in LABS}
PERIODS = [
    {"period": 1, "start": "09:00", "end": "10:00"},
    {"period": 2, "start": "10:00", "end": "11:00"},
    {"period": 3, "start": "11:15", "end": "12:15"},
    {"period": 4, "start": "12:15", "end": "13:15"},
    {"period": 5, "start": "14:00", "end": "15:00"},
    {"period": 6, "start": "15:00", "end": "16:00"},
]
BOOKING_KEYS = {"id", "roll_no", "lab_id", "date", "period", "created_at"}

_roll_counter = [0]


def new_roll():
    """A fresh, valid roll number that no other test uses."""
    _roll_counter[0] += 1
    return "CS%07d" % (1000000 + _roll_counter[0])


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class LabSlotTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.path.exists(SERVER):
            raise RuntimeError("backend/server.py does not exist yet")
        cls.tmp = tempfile.TemporaryDirectory()
        cls.port = free_port()
        env = dict(os.environ)
        env["LABSLOT_PORT"] = str(cls.port)
        env["LABSLOT_DB"] = os.path.join(cls.tmp.name, "labslot.db")
        env["LABSLOT_TODAY"] = TODAY
        cls.log = open(os.path.join(cls.tmp.name, "server.log"), "wb")
        cls.proc = subprocess.Popen(
            [sys.executable, SERVER], cwd=ROOT, env=env,
            stdout=cls.log, stderr=subprocess.STDOUT,
        )
        deadline = time.time() + 10
        while True:
            try:
                socket.create_connection(("127.0.0.1", cls.port), 0.5).close()
                break
            except OSError:
                if cls.proc.poll() is not None or time.time() > deadline:
                    cls._stop()
                    raise RuntimeError("server did not start")
                time.sleep(0.1)

    @classmethod
    def _stop(cls):
        if cls.proc.poll() is None:
            cls.proc.terminate()
            try:
                cls.proc.wait(5)
            except subprocess.TimeoutExpired:
                cls.proc.kill()
                cls.proc.wait()
        cls.log.close()
        cls.tmp.cleanup()

    @classmethod
    def tearDownClass(cls):
        cls._stop()

    # --- helpers -----------------------------------------------------

    def request(self, method, path, body=None, raw_body=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        headers = {}
        data = None
        if body is not None:
            data = json.dumps(body).encode()
        elif raw_body is not None:
            data = raw_body
        if data is not None:
            headers["Content-Type"] = "application/json"
            headers["Content-Length"] = str(len(data))
        conn.request(method, path, body=data, headers=headers)
        resp = conn.getresponse()
        payload = resp.read()
        ctype = resp.getheader("Content-Type", "")
        conn.close()
        return resp.status, payload, ctype

    def get_json(self, path):
        status, payload, ctype = self.request("GET", path)
        return status, (json.loads(payload) if payload else None), ctype

    def post_booking(self, **fields):
        status, payload, _ = self.request("POST", "/api/bookings", body=fields)
        return status, (json.loads(payload) if payload else None)

    def book(self, lab_id, date, period, roll_no=None):
        roll_no = roll_no or new_roll()
        status, data = self.post_booking(
            roll_no=roll_no, lab_id=lab_id, date=date, period=period)
        self.assertEqual(status, 201, data)
        return data

    def assertError(self, status, payload, ctype, expected_status, message=None):
        self.assertEqual(status, expected_status, payload)
        self.assertIn("application/json", ctype)
        data = json.loads(payload)
        self.assertIsInstance(data, dict)
        self.assertIn("error", data)
        self.assertIsInstance(data["error"], str)
        if message is not None:
            self.assertEqual(data["error"], message)


class TestLabsAndPeriods(LabSlotTestCase):
    def test_labs(self):
        status, data, ctype = self.get_json("/api/labs")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        self.assertEqual(sorted(data, key=lambda l: l["id"]), LABS)

    def test_periods(self):
        status, data, ctype = self.get_json("/api/periods")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        self.assertEqual(sorted(data, key=lambda p: p["period"]), PERIODS)

    def test_unknown_api_path_is_404(self):
        status, payload, ctype = self.request("GET", "/api/nothing-here")
        self.assertEqual(status, 404)


class TestAvailability(LabSlotTestCase):
    def test_shape_for_today(self):
        status, data, _ = self.get_json("/api/availability?date=" + TODAY)
        self.assertEqual(status, 200)
        self.assertEqual(data["date"], TODAY)
        self.assertEqual({l["lab_id"] for l in data["labs"]}, set(SEATS))
        for lab in data["labs"]:
            self.assertEqual(
                sorted(p["period"] for p in lab["periods"]), [1, 2, 3, 4, 5, 6])
            for p in lab["periods"]:
                self.assertEqual(p["booked"] + p["free"], SEATS[lab["lab_id"]])
                self.assertGreaterEqual(p["booked"], 0)

    def _slot(self, date, lab_id, period):
        _, data, _ = self.get_json("/api/availability?date=" + date)
        lab = next(l for l in data["labs"] if l["lab_id"] == lab_id)
        return next(p for p in lab["periods"] if p["period"] == period)

    def test_booking_reduces_free_seats(self):
        date = "2026-12-06"
        before = self._slot(date, "B", 4)
        self.book("B", date, 4)
        self.book("B", date, 4)
        after = self._slot(date, "B", 4)
        self.assertEqual(after["booked"], before["booked"] + 2)
        self.assertEqual(after["free"], before["free"] - 2)
        # Other slots on the same date are unaffected.
        self.assertEqual(self._slot(date, "A", 4)["booked"], 0)
        self.assertEqual(self._slot(date, "B", 5)["booked"], 0)

    def test_last_valid_date_ok(self):
        status, data, _ = self.get_json("/api/availability?date=" + LAST_VALID)
        self.assertEqual(status, 200)
        self.assertEqual(data["date"], LAST_VALID)

    def test_bad_dates_are_400(self):
        for q in ["?date=" + YESTERDAY, "?date=" + TOO_FAR, "?date=2026-13-01",
                  "?date=03-12-2026", "?date=abc", "?date=", "",
                  "?date=" + TODAY + "%0A"]:
            with self.subTest(q=q):
                status, payload, ctype = self.request("GET", "/api/availability" + q)
                self.assertError(status, payload, ctype, 400)


class TestCreateBooking(LabSlotTestCase):
    def test_create_returns_booking(self):
        roll = new_roll()
        status, data = self.post_booking(
            roll_no=roll, lab_id="A", date=TODAY, period=1)
        self.assertEqual(status, 201, data)
        self.assertEqual(set(data), BOOKING_KEYS)
        self.assertIsInstance(data["id"], int)
        self.assertEqual(data["roll_no"], roll)
        self.assertEqual(data["lab_id"], "A")
        self.assertEqual(data["date"], TODAY)
        self.assertEqual(data["period"], 1)
        self.assertRegex(data["created_at"],
                         r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")

    def test_create_response_is_json(self):
        body = {"roll_no": new_roll(), "lab_id": "B", "date": TODAY, "period": 2}
        status, payload, ctype = self.request("POST", "/api/bookings", body=body)
        self.assertEqual(status, 201)
        self.assertIn("application/json", ctype)

    def test_ids_are_distinct(self):
        a = self.book("C", TODAY, 6)
        b = self.book("C", TODAY, 6)
        self.assertNotEqual(a["id"], b["id"])

    def test_today_and_last_valid_date_accepted(self):
        self.book("A", TODAY, 6)
        self.book("A", LAST_VALID, 6)

    def _valid(self, **override):
        body = {"roll_no": new_roll(), "lab_id": "A", "date": TODAY, "period": 5}
        body.update(override)
        return body

    def test_invalid_fields_are_400(self):
        cases = {
            "lowercase roll": self._valid(roll_no="cs2026001"),
            "short roll": self._valid(roll_no="CS202600"),
            "long roll": self._valid(roll_no="CS20260011"),
            "three letters": self._valid(roll_no="CSE202600"),
            "roll with space": self._valid(roll_no="CS2026001 "),
            "unknown lab": self._valid(lab_id="D"),
            "lowercase lab": self._valid(lab_id="a"),
            "date in past": self._valid(date=YESTERDAY),
            "date too far": self._valid(date=TOO_FAR),
            "malformed date": self._valid(date="2026/12/03"),
            "impossible date": self._valid(date="2026-02-30"),
            "period 0": self._valid(period=0),
            "period 7": self._valid(period=7),
            "period null": self._valid(period=None),
            "period as string": self._valid(period="2"),
            "period as true": self._valid(period=True),
            "roll with trailing newline": self._valid(roll_no="CS2026001\n"),
        }
        for field in ["roll_no", "lab_id", "date", "period"]:
            body = self._valid()
            del body[field]
            cases["missing " + field] = body
        for name, body in cases.items():
            with self.subTest(name):
                status, payload, ctype = self.request(
                    "POST", "/api/bookings", body=body)
                self.assertError(status, payload, ctype, 400)

    def test_invalid_json_is_400(self):
        for raw in [b"not json", b"", b"[1, 2]"]:
            with self.subTest(raw=raw):
                status, payload, ctype = self.request(
                    "POST", "/api/bookings", raw_body=raw)
                self.assertError(status, payload, ctype, 400)

    def test_rejected_booking_is_not_stored(self):
        roll = new_roll()
        self.post_booking(roll_no=roll, lab_id="D", date=TODAY, period=1)
        _, data, _ = self.get_json("/api/bookings?roll_no=" + roll)
        self.assertEqual(data, [])


class TestConflicts(LabSlotTestCase):
    def test_lab_full(self):
        date = "2026-12-04"
        for _ in range(SEATS["C"]):
            self.book("C", date, 3)
        roll = new_roll()
        status, payload, ctype = self.request("POST", "/api/bookings", body={
            "roll_no": roll, "lab_id": "C", "date": date, "period": 3})
        self.assertError(status, payload, ctype, 409, "lab full")
        # The rejected student has no booking, and the slot shows 0 free.
        _, mine, _ = self.get_json("/api/bookings?roll_no=" + roll)
        self.assertEqual(mine, [])
        _, avail, _ = self.get_json("/api/availability?date=" + date)
        lab = next(l for l in avail["labs"] if l["lab_id"] == "C")
        slot = next(p for p in lab["periods"] if p["period"] == 3)
        self.assertEqual((slot["booked"], slot["free"]), (20, 0))
        # Another period in the same lab still has room.
        self.book("C", date, 4, roll_no=roll)

    def test_already_booked_on_this_date(self):
        date = "2026-12-05"
        roll = new_roll()
        self.book("A", date, 2, roll_no=roll)
        for lab_id, period in [("B", 3), ("A", 2), ("A", 5)]:
            with self.subTest(lab_id=lab_id, period=period):
                status, payload, ctype = self.request("POST", "/api/bookings", body={
                    "roll_no": roll, "lab_id": lab_id, "date": date, "period": period})
                self.assertError(status, payload, ctype, 409,
                                 "already booked on this date")
        _, mine, _ = self.get_json("/api/bookings?roll_no=" + roll)
        self.assertEqual(len(mine), 1)

    def test_same_student_can_book_other_dates(self):
        roll = new_roll()
        self.book("B", "2026-12-05", 6, roll_no=roll)
        self.book("B", "2026-12-06", 6, roll_no=roll)

    def test_can_rebook_after_cancel(self):
        roll = new_roll()
        b = self.book("B", "2026-12-05", 1, roll_no=roll)
        status, _, _ = self.request(
            "DELETE", "/api/bookings/%d?roll_no=%s" % (b["id"], roll))
        self.assertEqual(status, 204)
        self.book("C", "2026-12-05", 1, roll_no=roll)


class TestListBookings(LabSlotTestCase):
    def test_list_sorted_by_date_then_period(self):
        roll = new_roll()
        self.book("A", "2026-12-06", 1, roll_no=roll)
        self.book("B", TODAY, 4, roll_no=roll)
        self.book("C", "2026-12-04", 2, roll_no=roll)
        status, data, ctype = self.get_json("/api/bookings?roll_no=" + roll)
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        self.assertEqual([(b["date"], b["period"]) for b in data],
                         [(TODAY, 4), ("2026-12-04", 2), ("2026-12-06", 1)])
        for b in data:
            self.assertEqual(set(b), BOOKING_KEYS)
            self.assertEqual(b["roll_no"], roll)

    def test_only_own_bookings(self):
        mine, other = new_roll(), new_roll()
        self.book("A", TODAY, 3, roll_no=mine)
        self.book("A", TODAY, 3, roll_no=other)
        _, data, _ = self.get_json("/api/bookings?roll_no=" + mine)
        self.assertEqual([b["roll_no"] for b in data], [mine])

    def test_no_bookings_is_empty_list(self):
        status, data, _ = self.get_json("/api/bookings?roll_no=" + new_roll())
        self.assertEqual((status, data), (200, []))

    def test_bad_roll_no_is_400(self):
        for q in ["?roll_no=cs2026001", "?roll_no=CS12", "?roll_no=", "",
                  "?roll_no=CS2026001%0A"]:
            with self.subTest(q=q):
                status, payload, ctype = self.request("GET", "/api/bookings" + q)
                self.assertError(status, payload, ctype, 400)


class TestDeleteBooking(LabSlotTestCase):
    def test_delete_own_booking(self):
        roll = new_roll()
        b = self.book("B", TODAY, 1, roll_no=roll)
        status, payload, _ = self.request(
            "DELETE", "/api/bookings/%d?roll_no=%s" % (b["id"], roll))
        self.assertEqual(status, 204)
        self.assertEqual(payload, b"")
        _, data, _ = self.get_json("/api/bookings?roll_no=" + roll)
        self.assertEqual(data, [])

    def test_delete_twice_is_404(self):
        roll = new_roll()
        b = self.book("B", TODAY, 2, roll_no=roll)
        path = "/api/bookings/%d?roll_no=%s" % (b["id"], roll)
        self.assertEqual(self.request("DELETE", path)[0], 204)
        status, payload, ctype = self.request("DELETE", path)
        self.assertError(status, payload, ctype, 404)

    def test_delete_unknown_id_is_404(self):
        status, payload, ctype = self.request(
            "DELETE", "/api/bookings/999999?roll_no=" + new_roll())
        self.assertError(status, payload, ctype, 404)

    def test_delete_other_students_booking_is_404(self):
        owner, intruder = new_roll(), new_roll()
        b = self.book("B", TODAY, 3, roll_no=owner)
        status, payload, ctype = self.request(
            "DELETE", "/api/bookings/%d?roll_no=%s" % (b["id"], intruder))
        self.assertError(status, payload, ctype, 404)
        # Booking still exists for the owner.
        _, data, _ = self.get_json("/api/bookings?roll_no=" + owner)
        self.assertEqual([x["id"] for x in data], [b["id"]])

    def test_delete_without_roll_no_is_404(self):
        owner = new_roll()
        b = self.book("B", TODAY, 4, roll_no=owner)
        for path in ["/api/bookings/%d" % b["id"],
                     "/api/bookings/%d?roll_no=" % b["id"]]:
            with self.subTest(path=path):
                status, payload, ctype = self.request("DELETE", path)
                self.assertError(status, payload, ctype, 404)
        _, data, _ = self.get_json("/api/bookings?roll_no=" + owner)
        self.assertEqual([x["id"] for x in data], [b["id"]])

    def test_delete_frees_the_seat(self):
        date = "2026-12-07"
        roll = new_roll()
        b = self.book("A", date, 6, roll_no=roll)
        self.request("DELETE", "/api/bookings/%d?roll_no=%s" % (b["id"], roll))
        _, avail, _ = self.get_json("/api/availability?date=" + date)
        lab = next(l for l in avail["labs"] if l["lab_id"] == "A")
        slot = next(p for p in lab["periods"] if p["period"] == 6)
        self.assertEqual((slot["booked"], slot["free"]), (0, 30))


class TestSummary(LabSlotTestCase):
    def test_utilisation_rounding(self):
        # Each test class has its own server and database; within this
        # class, 2026-12-09 is used only here.
        date = LAST_VALID
        _, before, _ = self.get_json("/api/summary?date=" + date)
        base = {l["lab_id"]: l["booked_total"] for l in before["labs"]}
        self.assertEqual(base, {"A": 0, "B": 0, "C": 0})
        for p in [1, 2]:
            self.book("A", date, p)           # 2 / 180 * 100 = 1.111 -> 1.1
        self.book("B", date, 1)               # 1 / 144 * 100 = 0.694 -> 0.7
        for p in [1, 2, 3, 4, 5, 6, 1, 2, 3, 4, 5, 6, 1]:
            self.book("C", date, p)           # 13 / 120 * 100 = 10.833 -> 10.8
        status, data, ctype = self.get_json("/api/summary?date=" + date)
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        self.assertEqual(data["date"], date)
        labs = {l["lab_id"]: l for l in data["labs"]}
        self.assertEqual(set(labs), set(SEATS))
        expected = {"A": (2, 1.1), "B": (1, 0.7), "C": (13, 10.8)}
        for lab in LABS:
            row = labs[lab["id"]]
            with self.subTest(lab=lab["id"]):
                self.assertEqual(set(row), {"lab_id", "name", "seats",
                                            "booked_total", "utilisation_percent"})
                self.assertEqual(row["name"], lab["name"])
                self.assertEqual(row["seats"], lab["seats"])
                self.assertEqual(row["booked_total"], expected[lab["id"]][0])
                self.assertEqual(row["utilisation_percent"], expected[lab["id"]][1])
        self.assertEqual(len(data["bookings"]), 16)

    def test_zero_utilisation(self):
        # 2026-12-08 has no bookings until test_summary_lists_bookings;
        # check Lab B, which that test does not use.
        _, data, _ = self.get_json("/api/summary?date=2026-12-08")
        row = next(l for l in data["labs"] if l["lab_id"] == "B")
        self.assertEqual(row["booked_total"], 0)
        self.assertEqual(row["utilisation_percent"], 0)

    def test_summary_lists_bookings_for_that_date_only(self):
        date = "2026-12-08"
        b1 = self.book("A", date, 1)
        b2 = self.book("C", date, 5)
        self.book("A", "2026-12-07", 1)
        status, data, _ = self.get_json("/api/summary?date=" + date)
        self.assertEqual(status, 200)
        ids = sorted(b["id"] for b in data["bookings"])
        self.assertEqual(ids, sorted([b1["id"], b2["id"]]))
        for b in data["bookings"]:
            self.assertEqual(set(b), BOOKING_KEYS)
            self.assertEqual(b["date"], date)
        row = next(l for l in data["labs"] if l["lab_id"] == "A")
        self.assertEqual(row["utilisation_percent"], 0.6)  # 1/180 = 0.556

    def test_bad_dates_are_400(self):
        for q in ["?date=" + YESTERDAY, "?date=" + TOO_FAR, "?date=xyz", ""]:
            with self.subTest(q=q):
                status, payload, ctype = self.request("GET", "/api/summary" + q)
                self.assertError(status, payload, ctype, 400)


class TestStaticFiles(LabSlotTestCase):
    def _file(self, name):
        with open(os.path.join(FRONTEND, name), "rb") as f:
            return f.read()

    def test_root_serves_index(self):
        status, payload, ctype = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", ctype)
        self.assertEqual(payload, self._file("index.html"))

    def test_other_frontend_files(self):
        for name, kind in [("index.html", "text/html"),
                           ("incharge.html", "text/html"),
                           ("styles.css", "text/css"),
                           ("app.js", ""),
                           ("incharge.js", "")]:
            with self.subTest(name=name):
                status, payload, ctype = self.request("GET", "/" + name)
                self.assertEqual(status, 200)
                self.assertIn(kind, ctype)
                self.assertEqual(payload, self._file(name))

    def test_missing_file_is_404(self):
        status, _, _ = self.request("GET", "/no-such-file.html")
        self.assertEqual(status, 404)

    def test_paths_leaving_frontend_are_404(self):
        for path in ["/../backend/server.py",
                     "/../planning/CONTRACT.md",
                     "/%2e%2e/backend/server.py",
                     "/..%2fbackend%2fserver.py",
                     "/%2e%2e%2f%2e%2e%2fetc%2fpasswd",
                     "/../../../../../../etc/passwd",
                     "/..\\backend\\server.py"]:
            with self.subTest(path=path):
                status, payload, _ = self.request("GET", path)
                self.assertEqual(status, 404)
                self.assertNotIn(b"import ", payload)
                self.assertNotIn(b"API contract", payload)
                self.assertNotIn(b"root:", payload)


if __name__ == "__main__":
    unittest.main()
