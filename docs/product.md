# KasaBuena product and reliability review

## Next changes to prioritize

| Priority | Evidence and user impact | Acceptance test |
| --- | --- | --- |
| 1. Reliable startup | The [dashboard](../web/src/routes/+page.svelte) reads local storage before starting device loading. If the browser denies storage access, initialization can stop. | Deny storage in Playwright. Device cards still load, live updates start and the default grouping works. |
| 2. Slow connections | The [shared SSE broadcaster](../api/events.py) polls once for all subscribers, but each connection has an unbounded queue. A stalled client can retain obsolete snapshots. | Bound queued snapshots. Slow consumers receive the newest state, keepalives never replace unsent data, and a fast subscriber remains unaffected. |
| 3. Recovery confidence | The [app lifespan](../api/main.py) restores persisted state before starting workers. A permissions problem during a container upgrade can prevent startup. | Add an upgrade fixture with existing owner-writable state, an interrupted restore and an unwritable mount. Check that errors identify the path and no data is lost. |
| 4. Navigation and accessibility | The active tab is local state in the dashboard. Reloading loses the selected task. | Preserve the selected panel across reloads, support Back and Forward, and check keyboard focus and screen-reader tab names. |
| 5. Deployment boundaries | [Compose](../compose.yml) exposes port 8080 on host interfaces. The app is intended for a trusted LAN. | Offer a documented loopback-only example and explain how to put authentication in front of remote access. Validate both direct and proxied event streams. |

The coverage run also emitted unclosed SQLite connection warnings. Audit
[energy history](../api/energy_history.py) and [backup](../api/routers/backup.py).
A SQLite connection context handles the transaction, but explicit close is
still needed. Exercise success, rollback and repeated restores with resource
warnings enabled before closing this item.

The current architecture puts FastAPI, discovery, device control, scheduled work
and event fan-out in one process. Preserve single ownership of hardware polling
and automation. Before adding workers or replicas, measure device traffic and
test that one schedule fires only once. Prioritize frontend component tests for
discovery, failed actions and navigation alongside existing store tests.

## Local baseline

Run `just profile` with Docker. These measurements used a local ARM64 image
with fake devices and no published ports. The API figures use one warm HTTP
connection, one warm-up and 50 sequential requests per path. They exclude LAN
latency, discovery and physical device commands.

| Measurement | Median | p95 |
| --- | ---: | ---: |
| GET /api/health | 0.30 ms | 0.45 ms |
| GET /api/status | 0.26 ms | 0.32 ms |
| GET /api/devices | 0.23 ms | 0.26 ms |

All built JS and CSS chunks totaled 256,608 bytes, or 82,235 bytes compressed
individually with gzip. Measure the actual browser transfer before splitting
panels into lazy-loaded chunks. The local uncompressed Docker image decreased
from 359,294,015 to 254,831,659 bytes after moving uv and its cache out of the
runtime stage. Use these measurements as a starting point, without enforcing
timing limits across different machines.
