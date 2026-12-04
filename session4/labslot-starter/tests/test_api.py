"""Contract tests for the LabSlot API (planning/CONTRACT.md).

The server is started as a subprocess with:
  LABSLOT_TODAY  fixed date (not the real date, so the override is proven)
  LABSLOT_PORT   a free port
  LABSLOT_DB     a database file in a temporary directory
"""
import datetime
import http.client
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER = os.path.join(ROOT, "backend", "server.py")
FRONTEND = os.path.join(ROOT, "frontend")

TODAY = datetime.date(2030, 6, 28)  # the 7-day window crosses a month boundary


def day(offset):
    return (TODAY + datetime.timedelta(days=offset)).isoformat()


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class ServerTestCase(unittest.TestCase):
    """Starts one server with a fresh database per test class."""

    @classmethod
    def setUpClass(cls):
        if not os.path.exists(SERVER):
            raise unittest.SkipTest("backend/server.py does not exist yet")
        cls.tmpdir = tempfile.mkdtemp(prefix="labslot-test-")
        cls.port = free_port()
        env = dict(os.environ)
        env["LABSLOT_TODAY"] = TODAY.isoformat()
        env["LABSLOT_PORT"] = str(cls.port)
        env["LABSLOT_DB"] = os.path.join(cls.tmpdir, "labslot.db")
        cls.proc = subprocess.Popen(
            [sys.executable, SERVER], cwd=ROOT, env=env,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline = time.time() + 10
        while True:
            try:
                status, _, _ = cls._raw("GET", "/api/labs")
                if status == 200:
                    break
            except OSError:
                pass
            if cls.proc.poll() is not None or time.time() > deadline:
                cls._stop()
                raise RuntimeError("server did not start on port %d" % cls.port)
            time.sleep(0.1)

    @classmethod
    def tearDownClass(cls):
        cls._stop()

    @classmethod
    def _stop(cls):
        if cls.proc.poll() is None:
            cls.proc.terminate()
            try:
                cls.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                cls.proc.kill()
                cls.proc.wait()
        shutil.rmtree(cls.tmpdir, ignore_errors=True)

    @classmethod
    def _raw(cls, method, path, body=None, raw_body=None):
        """Send a request without any path normalisation. Returns (status, headers, bytes)."""
        conn = http.client.HTTPConnection("127.0.0.1", cls.port, timeout=5)
        headers = {}
        data = raw_body
        if body is not None:
            data = json.dumps(body).encode()
        if data is not None:
            headers["Content-Type"] = "application/json"
        try:
            conn.request(method, path, body=data, headers=headers)
            resp = conn.getresponse()
            return resp.status, resp.headers, resp.read()
        finally:
            conn.close()

    def request(self, method, path, body=None, raw_body=None):
        """Returns (status, parsed JSON or None, headers)."""
        status, headers, data = self._raw(method, path, body, raw_body)
        parsed = json.loads(data) if data else None
        return status, parsed, headers

    # Helpers -----------------------------------------------------------

    def book(self, roll_no, lab_id, date, period):
        return self.request("POST", "/api/bookings",
                            {"roll_no": roll_no, "lab_id": lab_id, "date": date, "period": period})

    def assertError(self, status, body, headers, expected_status, message=None):
        self.assertEqual(status, expected_status, body)
        self.assertIn("application/json", headers.get("Content-Type", ""))
        self.assertIsInstance(body, dict)
        self.assertIn("error", body)
        self.assertIsInstance(body["error"], str)
        if message is not None:
            self.assertEqual(body["error"], message)

    def availability(self, date):
        status, body, _ = self.request("GET", "/api/availability?date=" + date)
        self.assertEqual(status, 200)
        return {(lab["lab_id"], p["period"]): p for lab in body["labs"] for p in lab["periods"]}


class TestReferenceData(ServerTestCase):

    def test_labs(self):
        status, body, headers = self.request("GET", "/api/labs")
        self.assertEqual(status, 200)
        self.assertIn("application/json", headers.get("Content-Type", ""))
        self.assertEqual(body, [
            {"id": "A", "name": "Lab A", "seats": 30},
            {"id": "B", "name": "Lab B", "seats": 24},
            {"id": "C", "name": "Lab C", "seats": 20},
        ])

    def test_periods(self):
        status, body, headers = self.request("GET", "/api/periods")
        self.assertEqual(status, 200)
        self.assertIn("application/json", headers.get("Content-Type", ""))
        self.assertEqual(body, [
            {"period": 1, "start": "09:00", "end": "10:00"},
            {"period": 2, "start": "10:00", "end": "11:00"},
            {"period": 3, "start": "11:15", "end": "12:15"},
            {"period": 4, "start": "12:15", "end": "13:15"},
            {"period": 5, "start": "14:00", "end": "15:00"},
            {"period": 6, "start": "15:00", "end": "16:00"},
        ])


class TestDates(ServerTestCase):
    """The valid window is LABSLOT_TODAY and the next 6 days."""

    def test_every_day_in_window_is_valid(self):
        for offset in range(7):
            status, body, _ = self.request("GET", "/api/availability?date=" + day(offset))
            self.assertEqual(status, 200, day(offset))
            self.assertEqual(body["date"], day(offset))
            status, body, _ = self.request("GET", "/api/summary?date=" + day(offset))
            self.assertEqual(status, 200, day(offset))

    def test_dates_outside_window_or_malformed_are_400(self):
        bad = [day(-1), day(7), day(30), "", "2030-13-01", "2030-06-31", "28-06-2030",
               "2030-6-28", "today", datetime.date.today().isoformat()]
        for d in bad:
            if d in [day(i) for i in range(7)]:
                continue
            for path in ("/api/availability?date=", "/api/summary?date="):
                status, body, headers = self.request("GET", path + d)
                self.assertError(status, body, headers, 400)

    def test_missing_date_is_400(self):
        for path in ("/api/availability", "/api/summary"):
            status, body, headers = self.request("GET", path)
            self.assertError(status, body, headers, 400)


class TestAvailability(ServerTestCase):

    def test_shape_and_empty_counts(self):
        status, body, headers = self.request("GET", "/api/availability?date=" + day(0))
        self.assertEqual(status, 200)
        self.assertIn("application/json", headers.get("Content-Type", ""))
        self.assertEqual(body["date"], day(0))
        self.assertEqual([lab["lab_id"] for lab in body["labs"]], ["A", "B", "C"])
        seats = {"A": 30, "B": 24, "C": 20}
        for lab in body["labs"]:
            self.assertEqual([p["period"] for p in lab["periods"]], [1, 2, 3, 4, 5, 6])
            for p in lab["periods"]:
                self.assertEqual(p["booked"], 0)
                self.assertEqual(p["free"], seats[lab["lab_id"]])

    def test_counts_follow_bookings_and_cancellations(self):
        date = day(1)
        s1, b1, _ = self.book("AV0000001", "B", date, 3)
        s2, b2, _ = self.book("AV0000002", "B", date, 3)
        self.assertEqual((s1, s2), (201, 201))
        avail = self.availability(date)
        self.assertEqual(avail[("B", 3)], {"period": 3, "booked": 2, "free": 22})
        self.assertEqual(avail[("B", 4)]["booked"], 0)
        self.assertEqual(avail[("A", 3)]["booked"], 0)
        self.assertEqual(self.availability(day(2))[("B", 3)]["booked"], 0)

        status, _, _ = self.request("DELETE", "/api/bookings/%d?roll_no=AV0000001" % b1["id"])
        self.assertEqual(status, 204)
        self.assertEqual(self.availability(date)[("B", 3)], {"period": 3, "booked": 1, "free": 23})


class TestCreateBooking(ServerTestCase):

    def test_create_returns_booking(self):
        status, body, headers = self.book("CS2026001", "A", day(0), 2)
        self.assertEqual(status, 201, body)
        self.assertIn("application/json", headers.get("Content-Type", ""))
        self.assertEqual(set(body), {"id", "roll_no", "lab_id", "date", "period", "created_at"})
        self.assertIsInstance(body["id"], int)
        self.assertEqual(body["roll_no"], "CS2026001")
        self.assertEqual(body["lab_id"], "A")
        self.assertEqual(body["date"], day(0))
        self.assertEqual(body["period"], 2)
        self.assertRegex(body["created_at"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$")

    def test_ids_are_distinct(self):
        _, b1, _ = self.book("ID0000001", "A", day(3), 1)
        _, b2, _ = self.book("ID0000002", "A", day(3), 1)
        self.assertNotEqual(b1["id"], b2["id"])

    def test_last_day_of_window_is_bookable(self):
        status, _, _ = self.book("WN0000001", "C", day(6), 1)
        self.assertEqual(status, 201)

    def test_invalid_fields_are_400(self):
        good = {"roll_no": "IV0000001", "lab_id": "A", "date": day(0), "period": 1}
        cases = [
            {"roll_no": "cs2026001"},
            {"roll_no": "CS202600"},
            {"roll_no": "CS20260011"},
            {"roll_no": "C12026001"},
            {"roll_no": "CS2026001 "},
            {"roll_no": ""},
            {"roll_no": 2026001},
            {"lab_id": "D"},
            {"lab_id": "a"},
            {"lab_id": ""},
            {"date": day(-1)},
            {"date": day(7)},
            {"date": "2030-02-30"},
            {"date": "not-a-date"},
            {"period": 0},
            {"period": 7},
            {"period": -1},
            {"period": None},
            {"period": "1"},  # DECISIONS: period must be a JSON integer
            {"period": 1.5},
        ]
        for change in cases:
            payload = dict(good, **change)
            status, body, headers = self.request("POST", "/api/bookings", payload)
            self.assertError(status, body, headers, 400)
        for missing in good:
            payload = {k: v for k, v in good.items() if k != missing}
            status, body, headers = self.request("POST", "/api/bookings", payload)
            self.assertError(status, body, headers, 400)
        # nothing was stored by the rejected requests
        status, body, _ = self.request("GET", "/api/bookings?roll_no=IV0000001")
        self.assertEqual((status, body), (200, []))

    def test_malformed_body_is_400(self):
        for raw in (b"not json", b"", b"[]", b"\"text\""):
            status, body, headers = self.request("POST", "/api/bookings", raw_body=raw)
            self.assertError(status, body, headers, 400)

    def test_already_booked_on_this_date(self):
        date = day(2)
        status, _, _ = self.book("DU0000001", "A", date, 1)
        self.assertEqual(status, 201)
        for lab_id, period in (("A", 1), ("A", 5), ("C", 6)):
            status, body, headers = self.book("DU0000001", lab_id, date, period)
            self.assertError(status, body, headers, 409, "already booked on this date")
        # a different date is fine
        status, _, _ = self.book("DU0000001", "A", day(3), 1)
        self.assertEqual(status, 201)
        _, mine, _ = self.request("GET", "/api/bookings?roll_no=DU0000001")
        self.assertEqual(len(mine), 2)

    def test_lab_full(self):
        date = day(6)
        for i in range(20):  # Lab C has 20 seats
            status, body, _ = self.book("FU%07d" % (i + 1), "C", date, 6)
            self.assertEqual(status, 201, body)
        self.assertEqual(self.availability(date)[("C", 6)], {"period": 6, "booked": 20, "free": 0})
        status, body, headers = self.book("FU0000099", "C", date, 6)
        self.assertError(status, body, headers, 409, "lab full")
        # the student was not booked, and other labs/periods are still open
        _, mine, _ = self.request("GET", "/api/bookings?roll_no=FU0000099")
        self.assertEqual(mine, [])
        status, _, _ = self.book("FU0000099", "C", date, 5)
        self.assertEqual(status, 201)

    def test_both_409_rules_apply_already_booked_wins(self):
        # DECISIONS.md (backend-builder): "already booked on this date" wins over "lab full".
        date = day(5)
        for i in range(20):
            self.assertEqual(self.book("BO%07d" % i, "C", date, 2)[0], 201)
        status, body, headers = self.book("BO0000000", "C", date, 2)
        self.assertError(status, body, headers, 409, "already booked on this date")

    def test_rebook_after_cancel(self):
        date = day(4)
        _, b, _ = self.book("RB0000001", "B", date, 2)
        status, _, _ = self.request("DELETE", "/api/bookings/%d?roll_no=RB0000001" % b["id"])
        self.assertEqual(status, 204)
        status, _, _ = self.book("RB0000001", "C", date, 4)
        self.assertEqual(status, 201)


class TestListBookings(ServerTestCase):

    def test_own_bookings_sorted_by_date_then_period(self):
        roll = "LS0000001"
        for d, lab, p in ((day(3), "A", 2), (day(1), "B", 6), (day(5), "C", 1), (day(0), "A", 4)):
            status, _, _ = self.book(roll, lab, d, p)
            self.assertEqual(status, 201)
        self.book("LS0000002", "A", day(2), 1)  # someone else's booking
        status, body, headers = self.request("GET", "/api/bookings?roll_no=" + roll)
        self.assertEqual(status, 200)
        self.assertIn("application/json", headers.get("Content-Type", ""))
        self.assertEqual([(b["date"], b["period"]) for b in body],
                         [(day(0), 4), (day(1), 6), (day(3), 2), (day(5), 1)])
        for b in body:
            self.assertEqual(b["roll_no"], roll)
            self.assertEqual(set(b), {"id", "roll_no", "lab_id", "date", "period", "created_at"})

    def test_no_bookings_is_empty_list(self):
        status, body, _ = self.request("GET", "/api/bookings?roll_no=ZZ9999999")
        self.assertEqual((status, body), (200, []))

    def test_bad_or_missing_roll_no_is_400(self):
        for q in ("?roll_no=cs2026001", "?roll_no=CS26001", "?roll_no=", "?roll_no=CS2026001%27--", ""):
            status, body, headers = self.request("GET", "/api/bookings" + q)
            self.assertError(status, body, headers, 400)


class TestDeleteBooking(ServerTestCase):

    def test_delete_own_booking(self):
        _, b, _ = self.book("DL0000001", "A", day(1), 1)
        status, headers, data = self._raw("DELETE", "/api/bookings/%d?roll_no=DL0000001" % b["id"])
        self.assertEqual(status, 204)
        self.assertEqual(data, b"")
        _, mine, _ = self.request("GET", "/api/bookings?roll_no=DL0000001")
        self.assertEqual(mine, [])

    def test_delete_twice_is_404(self):
        _, b, _ = self.book("DL0000002", "A", day(1), 1)
        path = "/api/bookings/%d?roll_no=DL0000002" % b["id"]
        self.assertEqual(self.request("DELETE", path)[0], 204)
        status, body, headers = self.request("DELETE", path)
        self.assertError(status, body, headers, 404)

    def test_no_such_booking_is_404(self):
        status, body, headers = self.request("DELETE", "/api/bookings/999999?roll_no=DL0000003")
        self.assertError(status, body, headers, 404)

    def test_another_students_booking_is_404_and_untouched(self):
        _, b, _ = self.book("DL0000004", "B", day(2), 5)
        status, body, headers = self.request("DELETE", "/api/bookings/%d?roll_no=DL0000005" % b["id"])
        self.assertError(status, body, headers, 404)
        # same response as a missing booking: do not reveal that it exists
        _, missing_body, _ = self.request("DELETE", "/api/bookings/999998?roll_no=DL0000005")
        self.assertEqual(body, missing_body)
        _, mine, _ = self.request("GET", "/api/bookings?roll_no=DL0000004")
        self.assertEqual([x["id"] for x in mine], [b["id"]])


class TestSummary(ServerTestCase):

    def test_empty_summary(self):
        status, body, headers = self.request("GET", "/api/summary?date=" + day(0))
        self.assertEqual(status, 200)
        self.assertIn("application/json", headers.get("Content-Type", ""))
        self.assertEqual(body["date"], day(0))
        self.assertEqual(body["bookings"], [])
        self.assertEqual(body["labs"], [
            {"lab_id": "A", "name": "Lab A", "seats": 30, "booked_total": 0, "utilisation_percent": 0.0},
            {"lab_id": "B", "name": "Lab B", "seats": 24, "booked_total": 0, "utilisation_percent": 0.0},
            {"lab_id": "C", "name": "Lab C", "seats": 20, "booked_total": 0, "utilisation_percent": 0.0},
        ])

    def test_utilisation_rounding_and_bookings(self):
        date = day(5)
        made = []
        # A: 1 / 180 * 100 = 0.555... -> 0.6
        made.append(self.book("SM0000001", "A", date, 1)[1])
        # B: 2 / 144 * 100 = 1.388... -> 1.4 (different periods count toward the total)
        made.append(self.book("SM0000002", "B", date, 1)[1])
        made.append(self.book("SM0000003", "B", date, 6)[1])
        # C: 7 / 120 * 100 = 5.8333... -> 5.8
        for i in range(7):
            made.append(self.book("SM%07d" % (10 + i), "C", date, (i % 6) + 1)[1])
        # a booking on another date must not count
        self.book("SM0000099", "A", day(4), 1)

        status, body, _ = self.request("GET", "/api/summary?date=" + date)
        self.assertEqual(status, 200)
        labs = {lab["lab_id"]: lab for lab in body["labs"]}
        self.assertEqual(labs["A"]["booked_total"], 1)
        self.assertEqual(labs["A"]["utilisation_percent"], 0.6)
        self.assertEqual(labs["B"]["booked_total"], 2)
        self.assertEqual(labs["B"]["utilisation_percent"], 1.4)
        self.assertEqual(labs["C"]["booked_total"], 7)
        self.assertEqual(labs["C"]["utilisation_percent"], 5.8)
        self.assertEqual(sorted(b["id"] for b in body["bookings"]), sorted(b["id"] for b in made))
        for b in body["bookings"]:
            self.assertEqual(b["date"], date)
            self.assertEqual(set(b), {"id", "roll_no", "lab_id", "date", "period", "created_at"})

    def test_utilisation_full_period(self):
        # C: 20 / 120 * 100 = 16.666... -> 16.7
        date = day(6)
        for i in range(20):
            self.assertEqual(self.book("SF%07d" % i, "C", date, 3)[0], 201)
        _, body, _ = self.request("GET", "/api/summary?date=" + date)
        c = [lab for lab in body["labs"] if lab["lab_id"] == "C"][0]
        self.assertEqual(c["booked_total"], 20)
        self.assertEqual(c["utilisation_percent"], 16.7)


class TestStaticFiles(ServerTestCase):

    def read_frontend(self, name):
        path = os.path.join(FRONTEND, name)
        if not os.path.exists(path):
            self.skipTest("frontend/%s does not exist yet" % name)
        with open(path, "rb") as f:
            return f.read()

    def test_root_serves_index(self):
        expected = self.read_frontend("index.html")
        status, headers, data = self._raw("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers.get("Content-Type", ""))
        self.assertEqual(data, expected)

    def test_other_files_served_from_frontend(self):
        for name, ctype in (("index.html", "text/html"), ("incharge.html", "text/html"),
                            ("styles.css", "text/css")):
            expected = self.read_frontend(name)
            status, headers, data = self._raw("GET", "/" + name)
            self.assertEqual(status, 200, name)
            self.assertIn(ctype, headers.get("Content-Type", ""))
            self.assertEqual(data, expected)

    def test_missing_file_is_404(self):
        status, _, _ = self._raw("GET", "/no-such-file.html")
        self.assertEqual(status, 404)

    def test_paths_leaving_frontend_are_404(self):
        attempts = [
            "/../planning/PLAN.md",
            "/../backend/server.py",
            "/../../../../../../etc/passwd",
            "/%2e%2e/planning/PLAN.md",
            "/%2E%2E/backend/server.py",
            "/..%2fplanning%2fPLAN.md",
            "/%2e%2e%2fbackend%2fserver.py",
            "/frontend/../../planning/PLAN.md",
            "/..\\planning\\PLAN.md",
            "/" + os.path.join(ROOT, "planning", "PLAN.md").lstrip("/"),
            "//" + os.path.join(ROOT, "planning", "PLAN.md").lstrip("/"),
        ]
        with open(os.path.join(ROOT, "planning", "PLAN.md"), "rb") as f:
            plan = f.read()
        with open(SERVER, "rb") as f:
            server_src = f.read()
        for path in attempts:
            status, _, data = self._raw("GET", path)
            self.assertEqual(status, 404, path)
            self.assertNotEqual(data, plan, path)
            self.assertNotEqual(data, server_src, path)


if __name__ == "__main__":
    unittest.main()
