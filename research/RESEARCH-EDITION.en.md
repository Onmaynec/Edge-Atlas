# Research Edition: boundary and contrast vectors

Run from the checkout with CPython 3.12 and Node.js 24:

```bash
python -m pip install -r requirements.txt
npm ci --prefix research --ignore-scripts --no-audit --no-fund
python scripts/generate_research.py
python research/run_comparison.py --output dist/comparison.json --coverage-output dist/coverage.json --require-match
```

The [local experiment summary](results/research-edition-summary.json) records actual environment versions and counts; release files contain per-ID results and checksums.

| Sample | Tested | Matched |
|---|---:|---:|
| Python against explicit expectations | 12,791 | 12,791 |
| Node.js including SQLite | 8,658 | 8,658 |
| PostgreSQL/PGlite common SQL subset | 1,114 | 1,114 |

The peer samples overlap: 8,658 distinct cases have explicit peer comparisons; 4,133 do not. This is not standards completeness. Python and Node SQLite are different bindings/versions of the same engine; PGlite is embedded PostgreSQL WASM, not a network server.

- Unicode: algorithmic Hangul composition/decomposition, selected initial/medial/final Jamo boundaries. Not the official Unicode test corpus. Python uses Unicode 15.0.0 and local Node uses 17.0.
- JSON: escaped characters, raw ASCII boundaries, equal keys within one object versus separate objects. 232 of 373 unique-key profile cases differ from ordinary JSON.parse and Python default parsing.
- URI: literal versus percent-encoded characters in path, query and fragment. 154 of 847 differ from WHATWG URL acceptance; 158 differ from Python urlsplit with a hostname check. No network traffic.
- SQL: storage class comparisons, NULL/IS and IN/NOT IN; PostgreSQL comparisons are explicitly typed integer/NULL cases. CAST observations are separate.

coverage.json groups by operation, profile, scope and reference with match, mismatch, observed and not_applicable counts. reference_only_ids identifies cases without explicit peer comparison (observations may exist). mismatch_ids lists contract mismatches only. The environment and comparison.json preserve exact implementation versions and case-level actual/expected values. --require-match fails on comparison mismatches, not observational differences. Execution and malformed-report errors are not suppressed.

Synthetic original data only; all v0.4.0 records retain their original canonical digest.

## Coverage Expansion (v0.7.0)

Fourteen additional Node peer operations cover UTC calendar dates, BigInt integer boundaries, exact coordinate comparisons without binary64, localization strings, ASCII postal-code shapes, and Unicode display-name classes. Comparisons apply to the selected contract, not identity or deliverability. Missing IDs for these operations fail the experiment.

coverage.json 1.1.0 adds by_category and by_introduced_in. Counters peer_compared, reference_only, observed and mismatched refer to unique IDs; normative and policy partition the case count. Missing counters mean zero. Local results: [coverage-expansion-summary.json](results/coverage-expansion-summary.json).
