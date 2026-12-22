# Daily Work Sheet — 22/12/2026

## Today’s assigned tasks

Design a cache for the rental and resale screens, measure the difference under load and check that saved changes appear immediately.

## Tasks completed today

- Designed the cache and drew the request flow.
- Added caching for filtered searches, property details and city summaries.
- Tested price changes, withdrawal, relisting and overlapping reads and writes.
- Compared the same set of HTTP requests with caching off and on using k6.
- Documented the design, results and Windows setup.

## Work description

I worked on a property catalogue with 30,000 sample listings. The demo opens a Pune rental at ₹15,800 a month. After the price changes to ₹14,000, the property details, first search result and city starting price all show the new rent. Refreshing again uses the updated cache. In the k6 comparison, p95 response time fell from 12.98 ms to 2.09 ms across the two runs of 24,000 requests each.

## Problems faced

A slow database read can finish after someone saves a change. If that read puts the previous price back into the cache, the next visitor could see an outdated listing.

## How I solved them

Each pending read has its own event. A successful edit removes the affected entries and cancels those events. Before a reader saves its result, it checks whether it still owns the current event. A delayed read retries if its event has changed.

## Learning / key takeaways

A change to one property can affect its position on several pages and the city summary. I also learnt how to use p95 latency to compare slower requests and why a high cache hit rate depends on the workload.

## Pending tasks

Check the demo on my Windows computer and upload the design and k6 results to the portal.

## Tomorrow’s plan

Run the price edit and withdrawal examples locally, review the k6 results and submit the project links.

## Technologies / tools used

Python, SQLite, k6, Docker, GitHub Actions, Git, VS Code, Playwright and Canva.

## GitHub / project link

https://github.com/agrawalmeet2007-byte/property-listing-cache

## Supporting attachments

Use the design PDF, test report screenshot or price update screenshot.
