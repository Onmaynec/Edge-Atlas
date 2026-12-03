# Profiles v0.1.0

Normative expectations refer to a particular operation. A policy denotes an intentionally restricted EdgeAtlas contract, not universal requirements.

| Operation | Scope and criterion |
|---|---|
| unicode.nfc/nfd/nfkc/nfkd | Unicode 15.0.0, UAX #15 revision 53; equality of exact code-point sequences |
| number.int64_fits | Inclusive signed range -2^63 to 2^63-1 |
| number.uint64_fits | Inclusive unsigned range 0 to 2^64-1 |
| number.safe_integer | Safe integer interval ±(2^53-1), not all exactly representable binary64 integers |
| number.decimal_add | Finite fixed-point strings, exact sum without rounding, canonical output without redundant fractional zeroes or negative zero |
| date.gregorian | Proleptic Gregorian calendar, exactly ASCII YYYY-MM-DD, year 0001..9999 |
| date.rfc3339_subset | Uppercase T/Z; mandatory zone; seconds 00..59; optional fraction; syntactic numeric offset through ±23:59, not real zone validation |
| json.valid | RFC 8259 JSON text syntax, without NaN/Infinity extensions; duplicate names are syntactically valid |
| json.unique_keys | Additional policy: unique decoded member names within each object |
| json.decode_string | Decoding one valid JSON string |
| csv.rows | Restricted RFC 4180-style dialect: comma, double quotes, doubled quotes, CRLF records, strings only, no header or type inference |

The timestamp profile deliberately excludes leap seconds, lowercase t/z and year zero; it is not a complete RFC 3339 validator. CSV cases assert parsing of selected valid inputs rather than specifying recovery for malformed CSV. Invalid byte sequences and binary fixtures are available in v0.2.0 and v0.3.0.

[Reference registry](../../sources/references.json). Unicode 15.0.0 is pinned for the CPython 3.12 reference check. [Official list of Unicode 15.0.0 components](https://www.unicode.org/versions/components-15.0.0.html).


[v0.2.0 profiles](INTERNATIONAL.md).

[v0.3.0 profiles](FILES-FORMATS.md).

[v0.4.0 profiles](DATABASE-PROTOCOLS.md).
