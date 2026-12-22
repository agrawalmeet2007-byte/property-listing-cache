# Caching Layer Overhaul — Real Estate

## Completion note

I added an in-memory cache for property searches, listing details and city summaries. When a broker edits a price or withdraws a listing, the service clears the affected results. I also tested what happens when a slow read finishes after an edit, so an old price cannot slip back into the cache.

I ran k6 against 30,000 sample properties. With eight users repeatedly opening the same pages, p95 response time dropped from 12.98 ms to 2.09 ms. All 14 automated tests passed and none of the 48,000 requests failed. This demo uses one server process.

## Submission links

- [Repository](https://github.com/agrawalmeet2007-byte/property-listing-cache)
- [Design document with architecture diagram](https://github.com/agrawalmeet2007-byte/property-listing-cache/blob/main/docs/design-review.pdf)
- [Before and after results](https://github.com/agrawalmeet2007-byte/property-listing-cache/blob/main/docs/RESULTS.md)
- [Original k6 run](https://github.com/agrawalmeet2007-byte/property-listing-cache/actions/runs/51026943248)
- [Test report screenshot](https://github.com/agrawalmeet2007-byte/property-listing-cache/blob/main/docs/passing-tests.png)
- [Price update recording and screenshot](https://github.com/agrawalmeet2007-byte/property-listing-cache/releases/tag/demo-v1)
