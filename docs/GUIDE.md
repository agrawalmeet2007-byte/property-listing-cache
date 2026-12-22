# Walk through a price edit

A broker opens Pune rentals and sees the cheapest home in Baner. In a fresh demo the first result is property 201 at ₹15,800 per month. The property list, detail panel and city overview all show the same price. Click **Refresh listings**, change the asking price to 14000 and choose **Save price**. Each view should show ₹14,000. Refresh once more to see HIT for all three.

## Where the code runs

| File | What to follow |
| --- | --- |
| app.py | The server function binds to loopback and creates one shared catalogue. Handler.handle_route routes GET requests and JSON edits. reply writes the JSON or page and the X-Cache header. |
| listings.py | sample generates repeatable property records. Catalogue opens the database and creates an index. detail reads a single record, search filters active listings by city and transaction, and overview calculates counts and minimum prices. |
| cache.py | Cache.read checks the deadline and moves hits to the end of the LRU queue. One reader fetches a missing key while other readers wait. Cache.write commits the edit and removes affected entries and in-flight reads. stats takes a consistent snapshot of counters. |
| index.html | render calls the three GET endpoints. The editor sends a PATCH and fetches fresh results. All data is local to this demo. |
| test_cache.py | The tests use disposable databases, a controllable clock and thread events to reproduce expiry, simultaneous requests and stale reads. |
| load/compare.js and load/run.py | The JavaScript defines the k6 request mix and validates responses. Python starts and stops independent servers and saves their results. |

## HTTP reference

| Method and route | Example or result |
| --- | --- |
| GET / | Browser demo |
| GET /listings?city=Pune&kind=rent&page=1 | Up to 20 active homes, ordered by price then ID. Use Pune, Mumbai, Bengaluru, Hyderabad or Ahmedabad, and rent or resale. |
| GET /listings/201 | Individual listing, including active status |
| GET /overview | Active counts and minimum asking price by city and transaction |
| PATCH /listings/201 | Send application/json with a whole rupee price, an active boolean or both. |
| GET /metrics | Cache hits, misses, waits, entries, invalidations, expired entries, discards, evictions and bypasses |

Invalid edits return 400. Missing properties return 404. A temporary database failure returns 503. The local demo has no login. Use it on loopback with the generated listings only.

## Reproduce withdrawal in PowerShell

Start the app first. In a second terminal run these commands. The first PATCH removes the listing from active searches and the second restores it.

```powershell
$base = 'http://127.0.0.1:8095'
Invoke-RestMethod "$base/listings/201"
Invoke-RestMethod -Method Patch "$base/listings/201" -ContentType 'application/json' -Body '{"active":false}'
Invoke-RestMethod "$base/listings?city=Pune&kind=rent"
Invoke-RestMethod -Method Patch "$base/listings/201" -ContentType 'application/json' -Body '{"active":true}'
Invoke-RestMethod "$base/metrics"
```

## Run the load comparison

Stop the demo so port 8095 is free. Install k6 version 0.54.0 on your path, then run `py load/run.py` from the project root. Linux with Docker can run `python3 load/run.py --docker` to use the same pinned image as CI. Keep earlier evidence by moving an existing evidence folder before rerunning. The script uses a separate database per mode. The workflow also runs on a manual dispatch in GitHub Actions.

To turn off caching, stop the app and use `py app.py --no-cache`. This starts the same database in bypass mode. Stop it and start normally to re-enable the cache. Run one instance per database.
