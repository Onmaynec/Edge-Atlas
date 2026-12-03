# Encoding comparison: v0.2.0

Local environment: CPython 3.12.16 (Unicode 15.0.0), Node.js 24.22.3 (Unicode 17.0, ICU 78.3), Linux x86_64.

| Check | Matched | Total |
|---|---:|---:|
| CPython reference | 1977 | 1977 |
| Comparable Node subset | 1613 | 1613 |
| Node UTF-8 | 447 | 447 |
| Node UTF-16LE/BE | 376 | 376 |
| Node Base64 | 614 | 614 |

364 cases are outside the Node comparison. Separately, 16 of 30 original decimal arithmetic observations rendered differently with binary64; this is not a JavaScript conformance failure.

Buffer performs encoding, fatal TextDecoder with ignoreBOM performs strict UTF decoding, and Base64 canonical re-encoding checks the additional strict profile. Expected single-byte vectors and scalar boundaries are derived by arithmetic independently of the libraries under test. These results are not exhaustive conformance claims.

[Summary and environment](results/international-summary.json); the complete comparison.json is distributed with the release. Reproduce with `python research/run_comparison.py --output dist/comparison.json`.
