# How much time did the cache save?

**22/12/2026 · 30,000 synthetic listings · 8 virtual users**

In the longer run, 95% of requests finished within 2.09 ms with the cache on, down from 12.98 ms with the cache off. That is an **83.9% drop in p95 latency**, calculated from the unrounded timings. The same eight users completed about 4.9 times as many requests per second.

| k6 measurement | Cache off | Cache on |
| --- | ---: | ---: |
| HTTP requests | 24,000 | 24,000 |
| Median | 3.94 ms | 0.88 ms |
| Average | 5.31 ms | 0.99 ms |
| 95th percentile | 12.98 ms | 2.09 ms |
| 99th percentile | 15.61 ms | 2.94 ms |
| Maximum | 22.41 ms | 11.72 ms |
| Requests per second | 1,426.6 | 6,997.5 |
| Failed requests | 0 | 0 |
| Response checks passed | 100% | 100% |

[Full-precision results](k6.json) · [Original GitHub Actions run](https://github.com/agrawalmeet2007-byte/property-listing-cache/actions/runs/51026943248)

## What changed between runs?

The [runner](../load/run.py) starts a fresh Python service for each mode on the same Linux GitHub Actions runner. Both databases use the same seed and SQLite index. The first server bypasses the cache. The second starts with an empty cache. Database creation happens before measurement. k6 0.54.0 uses loopback HTTP and records request duration in milliseconds.

Each user makes 3,000 requests without pauses. The [request mix](../load/compare.js) repeats five filtered searches, three property details and two requests for the same overview in each group of ten. That gives nine distinct keys. The test checks status, cache mode and the expected response shape or listing identity.

The enabled run logged nine misses and 23,991 hits, a 99.96% hit rate. Ten waits occurred while another reader filled a key. Those readers retry the lookup and are already counted in the totals. Reusing the response avoids reconnecting to SQLite, calculating summaries and formatting each result as JSON.

## How far do these results apply?

The same few pages were requested repeatedly with no edits or expiry during the run. This is a favourable case for caching. More filters, frequent edits or multiple servers would change the outcome. The timings exclude browser rendering and a customer's network connection.

An [earlier run](https://github.com/agrawalmeet2007-byte/property-listing-cache/actions/runs/51026668804) used 2,400 requests per mode. Its p95 fell from 11.95 ms to 1.79 ms with zero failures. The shorter run had lower cached throughput of 2,190.7 requests per second. The [two measurements](short-run.json) show why the throughput figure should be treated as a run-specific observation.

## Freshness is a separate check

The [automated tests](tests.txt) cover price changes, withdrawal, relisting and a delayed reader that could otherwise repopulate the cache with an old price. A successful write invalidates dependent entries and pending reads before the service acknowledges it. The [design](../DESIGN.md) describes the boundary for requests already in progress.

## Repeat the comparison

1. Stop any demo on port 8095. Move an existing evidence directory to a backup first. The runner refuses to reuse an old database.
2. From the repository root, run `py load/run.py` on Windows with k6 0.54.0 installed, or `python3 load/run.py --docker` on Linux with Docker.
3. Read `evidence/before.json` and `evidence/after.json`. Check the failure count, response checks, p95 and cache counters. The same job is available under **Actions → Cache tests and k6 comparison → Run workflow**.
