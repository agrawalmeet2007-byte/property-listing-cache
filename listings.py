"""SQLite access, display formatting and cache policy."""
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone, timedelta
from time import time

from cache import Cache

CITIES = {"Pune": "Baner", "Mumbai": "Powai", "Bengaluru": "Indiranagar",
          "Hyderabad": "Kondapur", "Ahmedabad": "Bodakdev"}
KINDS = ("rent", "resale")
IST = timezone(timedelta(hours=5, minutes=30))


def indian(value):
    digits = str(value)
    head, result = digits[:-3], digits[-3:]
    while head:
        result = head[-2:] + "," + result
        head = head[:-2]
    return result


def encode(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()


def display(row):
    info = dict(row)
    info["asking"] = "₹" + indian(row["price"]) + ("/month" if row["kind"] == "rent" else "")
    info["updated"] = datetime.fromtimestamp(row["updated"], IST).strftime("%d/%m/%Y %H:%M:%S IST")
    return info


def sample(i):
    city = list(CITIES)[(i - 1) % len(CITIES)]
    kind = KINDS[((i - 1) // len(CITIES)) % 2]
    rooms = 1 + ((i - 1) // 10) % 4
    rent = 10000 + rooms * 5500 + (i * 283 % 180) * 100
    price = rent if kind == "rent" else rent * 350
    return (i, city, CITIES[city], kind, rooms, price, 1, 1767225600 + i * 600)


class Catalogue:
    def __init__(self, path, count=30000, enabled=True):
        self.path = path
        self.cache = Cache(enabled=enabled)
        with closing(self.connect()) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS listings(
                    id INTEGER PRIMARY KEY, city TEXT, area TEXT, kind TEXT,
                    rooms INTEGER, price INTEGER CHECK(price>0), active INTEGER, updated INTEGER
                );
                CREATE INDEX IF NOT EXISTS by_market ON listings(active,city,kind,price,id);
            """)
            db.execute("BEGIN IMMEDIATE")
            if not db.execute("SELECT 1 FROM listings LIMIT 1").fetchone():
                db.executemany("INSERT INTO listings VALUES (?,?,?,?,?,?,?,?)",
                               (sample(i) for i in range(1, count + 1)))

    def connect(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        return db

    def detail(self, listing_id):
        def load():
            with closing(self.connect()) as db:
                row = db.execute("SELECT * FROM listings WHERE id=?", (listing_id,)).fetchone()
                if row is None:
                    raise LookupError("Listing not found")
                return encode(display(row))
        return self.cache.read(("detail", listing_id), 120, load)

    def search(self, city, kind, page=1):
        if city not in CITIES or kind not in KINDS or not 1 <= page <= 5000:
            raise ValueError("Choose a valid city, kind and page")
        def load():
            with closing(self.connect()) as db:
                rows = db.execute("""SELECT * FROM listings WHERE active=1 AND city=? AND kind=?
                                     ORDER BY price,id LIMIT 20 OFFSET ?""", (city, kind, (page-1)*20))
                return encode([display(row) for row in rows])
        return self.cache.read(("search", city, kind, page), 60, load)

    def overview(self):
        def load():
            with closing(self.connect()) as db:
                rows = db.execute("""SELECT city,kind,count(*) AS n,min(price) AS low
                                     FROM listings WHERE active=1 GROUP BY city,kind ORDER BY city,kind""")
                return encode([dict(city=r["city"], kind=r["kind"], available=indian(r["n"]),
                                    starting="₹"+indian(r["low"])) for r in rows])
        return self.cache.read(("overview",), 30, load)

    def edit(self, listing_id, fields):
        if not isinstance(fields, dict) or not fields or fields.keys() - {"price", "active"}:
            raise ValueError("Provide price or active")
        if "price" in fields and (type(fields["price"]) is not int or not 1 <= fields["price"] <= 10**10):
            raise ValueError("Use a positive whole rupee amount up to ₹10,00,00,00,000")
        if "active" in fields and type(fields["active"]) is not bool:
            raise ValueError("active must be a boolean")

        def commit():
            with closing(self.connect()) as db, db:
                changed = db.execute("""UPDATE listings SET price=coalesce(?,price),
                                        active=coalesce(?,active),updated=? WHERE id=?""",
                                     (fields.get("price"), fields.get("active"), int(time()), listing_id))
                if not changed.rowcount:
                    raise LookupError("Listing not found")
                row = db.execute("SELECT * FROM listings WHERE id=?", (listing_id,)).fetchone()
                return encode(display(row))
        return self.cache.write(listing_id, commit)
