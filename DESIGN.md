# Property listing cache design

A broker frequently reopens the same rental search, checks a resale listing and reviews the number of homes available in each city. The demo uses generated listings in SQLite and one Python server. The server owns every write. Each response includes formatted rupees and IST dates.

## Architecture

```mermaid
flowchart TD
  B[Broker or k6] --> R[HTTP routes]
  R -->|Read| C{Fresh cache entry?}
  C -->|Hit| J[Return JSON]
  C -->|Miss| L[One loader per key]
  L --> D[(SQLite)]
  D --> F{Loader still current?}
  F -->|Yes| P[Store response with expiry]
  P --> J
  F -->|No| C
  R -->|Edit listing| W[Validate and lock]
  W --> T[Commit transaction]
  T --> D
  T --> I[Invalidate entries and pending loads]
  I --> A[Release lock and acknowledge]
```

## Keys and lifetime

| Screen | Key | Lifetime | Update policy |
| --- | --- | --- | --- |
| Search | City, transaction type and page | 60 s | Drop every search page after a write. Prices change ordering and a listing can enter a previously empty result. |
| Details | Property ID | 120 s | Drop just that listing. Missing listings are never cached. |
| Overview | One shared summary | 30 s | Drop on every change to counts or prices. |

The cache holds up to 256 JSON byte strings and evicts the least recently used key when full. Expiry uses a monotonic clock. Cache hits reuse immutable bytes. Responses carry Cache-Control no-store so a browser refresh reaches the server.

## Freshness guarantee

The cache lock covers the database commit and invalidation. If a transaction fails, the existing data stays valid. A read started after a successful edit sees the new state or a later edit. A read that already obtained the old result before the write can finish in transit.

On a miss, one reader loads outside the lock. Other readers for that key wait on an event. A writer removes the affected event and wakes the waiters. Before publishing its result, the loader checks the event's identity under the lock. If its event has been replaced or removed, the loader discards its result and retries. Failures wake waiters too.

## Trade-offs

A local cache keeps the Windows setup small and avoids a network hop. Independent workers would each have their own cache. This design requires one process and all changes through the service. A multi-instance deployment would need shared version keys or coordinated invalidation across instances, plus durable delivery of committed changes.

Clearing all search pages costs extra misses after edits but covers changes to rankings, filters, page boundaries and empty results. The lock briefly delays hits while a write commits. A write-heavy service should measure that delay before adopting this design. The cache can be bypassed at launch for comparison or rollback. SQLite remains authoritative.
