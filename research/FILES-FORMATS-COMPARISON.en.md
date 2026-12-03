# Files & Formats comparison

Corpus: v0.3.0, 4,779 records. Run `python research/run_comparison.py --output dist/comparison.json` with CPython 3.12 and Node.js 24 after installing requirements. Full per-record results are distributed with the release. The checked-in [summary](results/files-formats-summary.json) describes a Linux x86_64 run; actual release environments are recorded in the release report.

| Comparison | Tested | Matches |
|---|---:|---:|
| Python reference vs explicit expectations | 4,779 | 4,779 |
| Node.js vs explicit expectations | 2,596 | 2,596 |
| Of which UTF-32 (new) | 490 | 490 |
| Of which media (new) | 493 | 493 |

The Node comparison uses explicit scalar-to-32-bit arithmetic and Buffer reads/writes; the media implementation independently reads fields and calculates PNG CRC bit by bit. It provides corroboration of the profiles, not conformance certification. 2,183 cases are not cross-compared; filesystem, XML/YAML and other policies remain reference-tested. Of 30 decimal observations, 16 binary64-rendered values differ from the exact decimal result; this is descriptive, not counted as a failure.

## XML name observation

XML 1.0 Fifth Edition [NameStartChar and NameChar](https://www.w3.org/TR/REC-xml/#NT-NameChar) permit U+200C–U+200D and U+203F–U+2040 in a noninitial name position. In the recorded CPython/Expat run, parsing single-element documents with names `a\u200cb`, `a\u200db`, `a\u203fb`, and `a\u2040b` (escapes denote literal code points) rejected all four. This measures the installed parser, not all XML processors. These inputs are kept outside the normative pass/fail corpus; the report records results with the Expat version. The restricted XML profile must not be used as a claim of full XML 1.0 conformance.
