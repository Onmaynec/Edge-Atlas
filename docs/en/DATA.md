# Data contract — v0.7.0

Canonical source: UTF-8 JSONL in data/<category>/<shard>.jsonl. One record per line; exports are sorted by ID. Published IDs are never reassigned. See [case.schema.json](../../schemas/case.schema.json).

| Field | Meaning |
|---|---|
| id, revision, schema_version | Stable ID, revision and schema version |
| category, subcategory, tags | Classification |
| title, description | Localized ru/en objects |
| input | Exact typed value |
| operation | Operation ID from taxonomy/operations.json |
| expectations | Scope (normative/policy), profile, equals assertion and typed expected value |
| provenance, license | Original fixture, methodology reference, SPDX CC0-1.0 |
| verification | Comparison method and reference runtime |
| status, risk, introduced_in | Lifecycle, risk and first release |

v0.1 has one expectation per case. Integer and decimal strings preserve exact representations without conversion to binary64. decimal_pair has two operands; rows contains arrays of fields. json_text and csv_text preserve meaningful characters, including CR/LF and escaped NUL. Serialization does not normalize Unicode.

JSON and JSONL contain complete objects. CSV and Parquet contain flat index columns plus complete canonical case_json; potentially spreadsheet-interpreted display fields in CSV are escaped. SQLite has categories, sources, operations, cases, case_texts, expectations, case_sources and case_tags; cases.case_json retains the full object. Open downloaded SQLite databases read-only.

The manifest records versions, counts, source commit when supplied, sizes and SHA-256. SHA256SUMS covers the five exports, manifest and license. Verification round-trips the complete logical record in each format. Byte-for-byte SQLite/Parquet equality across tool versions is not promised.

IDs are stable and never reused. Semantic corrections use a new revision or replacement ID. Changes before 1.0 are explicitly documented; previous release assets remain unchanged.


Schema 0.2.0 adds types and provenance; prior records retain schema_version 0.1.0 and are validated using the [legacy schema](../../schemas/case-0.1.0.json). The manifest lists record_schema_versions. See [international profiles](INTERNATIONAL.md).

Schema 0.3.0 adds `byte_facts`: for each `bytes_hex` value (`input` or `expected`), its decoded byte length and SHA-256. Validation recomputes these even without executing the reference. Records at 0.2.0 use the [retained schema](../../schemas/case-0.2.0.json). See [file and format profiles](FILES-FORMATS.md).

Schema 0.4.0 adds `sql_args` and `sql_rows` (NULL, string, or safe integer; large integer results represented as strings), `uri_text`, `http_text`, `ip_text`, and stable error codes. Records at 0.3.0 keep their [schema](../../schemas/case-0.3.0.json). SQL dialect and scenario are specified in the [taxonomy](../../taxonomy/operations.json). See [profiles](DATABASE-PROTOCOLS.md).

Schema 0.5.0 retains the 0.4.0 fields and identifies the new record generation. All five schemas remain available in the catalog.

Schema 0.7.0 retains the 0.6.0 fields and identifies the new generation; all seven schemas remain in the catalog.
