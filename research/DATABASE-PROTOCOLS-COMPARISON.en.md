# Database & protocols comparison

Reproduce: install requirements, run `npm ci --prefix research --ignore-scripts --no-audit --no-fund`, then `python research/run_comparison.py --output dist/comparison.json`. [Summary](results/database-protocols-summary.json) records the local Linux run; the full release report records its actual environments and per-case outcomes.

| Comparison | Tested | Matches |
|---|---:|---:|
| Python reference against explicit expectations | 9,512 | 9,512 |
| Node.js (including bundled SQLite) against expectations | 6,411 | 6,411 |
| PostgreSQL common SQL subset in PGlite 0.6.1 | 449 | 449 |

The two SQLite engines use separate language bindings and may be different SQLite versions; this is not an independent database design. The embedded PostgreSQL engine uses explicit parameter types and equivalent SQL syntax, translating boolean results to 0/1/NULL. Only integer/NULL comparisons, aggregates, IN and single-row joins are cross-dialect assertions. PostgreSQL WASM is not a networked PostgreSQL server or a certification of all PostgreSQL versions. The 449 cases overlap the Node population, not additional corpus records.

## Observations (not conformance gates)

- SQLite CAST of the text 1.9, 1e3 and 42tail yields 1, 1 and 42; the tested PostgreSQL bigint cast rejects these text inputs. Over-limit decimal text saturates in SQLite and produces SQLSTATE 22003 in PostgreSQL.
- Of 83 HTTP URI cases, WHATWG URL acceptance differs from the restricted profile in 17; Python urlsplit with a nonempty host differs in 21. The operations are deliberately not equivalent, and acceptance is not evidence that a URL can be reached.
- In the 73 response examples, Python http.client header parsing and the strict complete-message policy differ for 44. Header acceptance does not ensure the body length or framing is valid; no socket or server is used.
- Chunked body tests compare matched exact byte outputs or explicit rejection in two independent small implementations, not end-to-end HTTP traffic.

Prior decimal and XML-name observations remain in the report. Uncompared cases and profile limitations are explicit. Source rules: [SQLite datatypes](https://www.sqlite.org/datatype3.html), [PostgreSQL comparison](https://www.postgresql.org/docs/current/functions-comparison.html), [RFC 9112](https://www.rfc-editor.org/rfc/rfc9112.html).
