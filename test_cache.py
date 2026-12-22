import json
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from cache import Cache
from listings import Catalogue, indian


class CacheTests(unittest.TestCase):
    def test_expiry_at_exact_deadline(self):
        now = [0]
        cache = Cache(clock=lambda: now[0])
        key = ("detail",1)
        self.assertEqual(cache.read(key,5,lambda: b"a"),(b"a","MISS"))
        now[0] = 4
        self.assertEqual(cache.read(key,5,lambda: b"b"),(b"a","HIT"))
        now[0] = 5
        self.assertEqual(cache.read(key,5,lambda: b"b"),(b"b","MISS"))

    def test_lru_bound(self):
        cache = Cache(capacity=2)
        for i in [1,2,1,3]:
            cache.read(("detail",i),60,lambda: b"x")
        self.assertEqual(cache.read(("detail",2),60,lambda: b"y")[1],"MISS")
        self.assertEqual(cache.stats()["entries"],2)

    def test_slow_reader_cannot_restore_old_price(self):
        cache = Cache()
        ready, release = threading.Event(), threading.Event()
        key = ("detail",1)
        def slow_read():
            ready.set()
            if not release.wait(5):
                raise TimeoutError
            return b"old"
        with ThreadPoolExecutor() as pool:
            future = pool.submit(cache.read,key,60,slow_read)
            self.assertTrue(ready.wait(5))
            cache.write(1,lambda: None)
            cache.read(key,60,lambda: b"new")
            release.set()
            self.assertEqual(future.result(timeout=5)[0],b"new")
        self.assertEqual(cache.stats()["discarded"],1)

    def test_concurrent_cold_key_loads_once(self):
        cache = Cache()
        gate = threading.Barrier(12)
        def reader(_):
            gate.wait(timeout=5)
            return cache.read(("overview",),30,lambda: b"response")
        with ThreadPoolExecutor(max_workers=12) as pool:
            replies = list(pool.map(reader,range(12)))
        self.assertEqual(replies.count((b"response","MISS")),1)
        self.assertEqual(replies.count((b"response","HIT")),11)

    def test_loader_failure_does_not_poison_key(self):
        cache = Cache()
        with self.assertRaises(ZeroDivisionError):
            cache.read(("overview",),60,lambda: 1/0)
        self.assertEqual(cache.read(("overview",),60,lambda: b"ok")[0],b"ok")


class ListingTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = Catalogue(Path(directory.name)/"listings.db",count=500)

    def test_price_refreshes_all_dependent_screens(self):
        s = self.store
        s.search("Pune","rent")
        s.overview()
        s.detail(1)
        s.detail(2)
        s.edit(1,{"price":12000})
        self.assertEqual(json.loads(s.detail(1)[0])["asking"],"₹12,000/month")
        self.assertEqual(json.loads(s.search("Pune","rent")[0])[0]["id"],1)
        group = next(x for x in json.loads(s.overview()[0]) if x["city"]=="Pune" and x["kind"]=="rent")
        self.assertEqual(group["starting"],"₹12,000")
        self.assertEqual(s.detail(2)[1],"HIT")

    def test_withdrawal_refills_page_and_relisting_restores_it(self):
        s = self.store
        page1 = json.loads(s.search("Mumbai","resale")[0])
        page2 = json.loads(s.search("Mumbai","resale",2)[0])
        item = page1[0]["id"]
        s.edit(item,{"active":False})
        self.assertEqual(json.loads(s.detail(item)[0])["active"],0)
        self.assertEqual(json.loads(s.search("Mumbai","resale")[0]),page1[1:]+page2[:1])
        self.assertEqual(json.loads(s.search("Mumbai","resale",2)[0])[0],page2[1])
        s.edit(item,{"active":True})
        self.assertEqual(json.loads(s.search("Mumbai","resale")[0])[0]["id"],item)

    def test_empty_search_repopulates(self):
        s = self.store
        for listing in range(1,501,10):
            s.edit(listing,{"active":False})
        self.assertEqual(s.search("Pune","rent")[0], b"[]")
        s.edit(1,{"active":True})
        rows,status = s.search("Pune","rent")
        self.assertEqual(status,"MISS")
        self.assertEqual(json.loads(rows)[0]["id"],1)

    def test_failed_edit_preserves_valid_entry(self):
        s = self.store
        body,_ = s.detail(1)
        with self.assertRaises(ValueError):
            s.edit(1,{"price":-1})
        with self.assertRaises(LookupError):
            s.edit(999,{"active":True})
        self.assertEqual(s.detail(1),(body,"HIT"))

    def test_indian_grouping_and_ist(self):
        self.assertEqual(indian(12345678),"1,23,45,678")
        self.assertEqual(json.loads(self.store.detail(1)[0])["updated"],"01/01/2026 05:40:00 IST")

    def test_disabled_cache_reads_sqlite_each_time(self):
        store = Catalogue(self.store.path,enabled=False)
        self.assertEqual(store.detail(1)[1],"BYPASS")
        store.edit(1,{"price":25000})
        self.assertEqual(json.loads(store.detail(1)[0])["price"],25000)
