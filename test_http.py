"""Verify the three screens through the same HTTP routes used by the browser."""
import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from app import server


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.http = server(Path(cls.temp.name) / "test.db", 0)
        cls.worker = threading.Thread(target=cls.http.serve_forever, daemon=True)
        cls.worker.start()

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.worker.join()
        cls.http.server_close()
        cls.temp.cleanup()

    def call(self, endpoint, fields=None):
        request = Request(f"http://127.0.0.1:{self.http.server_port}{endpoint}")
        if fields is not None:
            request.method = "PATCH"
            request.add_header("Content-Type", "application/json")
            request.data = json.dumps(fields).encode()
        with urlopen(request, timeout=5) as response:
            return json.load(response), response.headers["X-Cache"]

    def test_refresh_after_save(self):
        for path in ("/listings", "/listings/201", "/overview"):
            self.call(path)
            self.assertEqual(self.call(path)[1], "HIT")
        self.call("/listings/201", {"price": 14000})
        detail, status = self.call("/listings/201")
        self.assertEqual((detail["price"], status), (14000, "MISS"))
        rows, status = self.call("/listings")
        self.assertEqual((rows[0]["price"], status), (14000, "MISS"))
        groups, status = self.call("/overview")
        pune = next(g for g in groups if g["city"] == "Pune" and g["kind"] == "rent")
        self.assertEqual((pune["starting"], status), ("₹14,000", "MISS"))
        self.assertEqual(self.call("/listings/201"), (detail, "HIT"))

    def test_invalid_payload_keeps_current_price(self):
        original = self.call("/listings/7")[0]
        with self.assertRaises(HTTPError) as error:
            self.call("/listings/7", {"price": False})
        self.assertEqual(error.exception.code, 400)
        error.exception.close()
        self.assertEqual(self.call("/listings/7"), (original, "HIT"))

    def test_filter_keys_are_isolated(self):
        rows, _ = self.call("/listings?city=Mumbai&kind=resale")
        self.assertTrue(all(r["city"] == "Mumbai" and r["kind"] == "resale" for r in rows))
        self.assertEqual(self.call("/listings?kind=resale&city=Mumbai")[1], "HIT")
        self.assertEqual(self.call("/listings?city=Mumbai&kind=rent")[0][0]["kind"], "rent")
