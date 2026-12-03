<div align="center">
  <img src="assets/logo.svg" width="92" alt="EdgeAtlas">

  <h1>EdgeAtlas</h1>
  <p>Open edge cases for reliable data processing.</p>

  [Русский](README.md) · [Releases](https://github.com/Onmaynec/Edge-Atlas/releases) · [Documentation](docs/en/) · [Research](research/DATABASE-PROTOCOLS-COMPARISON.en.md)
</div>

EdgeAtlas is a versioned corpus of small, reproducible edge cases: unusual Unicode text, numeric boundaries, invalid dates, JSON syntax and CSV records. Each case records exact input, operation, expected result, applicability profile and provenance.

## v0.4.0

| Category | Cases |
|---|---:|
| Unicode | 88 |
| Numbers | 294 |
| Dates and time | 470 |
| JSON, CSV, XML and YAML | 642 |
| Files and paths | 1,356 |
| Media | 493 |
| Encodings | 1,927 |
| Names | 63 |
| Addresses and geography | 71 |
| Localization | 89 |
| Databases and SQL | 2,077 |
| HTTP and networks | 1,942 |
| **Total** | 9,512 |

79 operations across all 12 categories. All 4,779 earlier records are unchanged. Additions include SQLite, HTTP/1.1, URI, IP, cookie and MIME profiles, a complete 400-year leap cycle, integer boundaries and duplicate JSON keys. Node.js and PostgreSQL (PGlite) comparisons are published separately. This is not an exhaustive standards suite.

[SQL and protocols](docs/en/DATABASE-PROTOCOLS.md) · [New experiment](research/DATABASE-PROTOCOLS-COMPARISON.en.md) · [Local and GitHub Pages catalog](docs/en/CATALOG.md)

## Getting the data

Download JSON, JSONL, CSV, SQLite or Parquet from [Releases](https://github.com/Onmaynec/Edge-Atlas/releases), and verify SHA-256 against that release's manifest. Canonical source shards are in [data/](data/).

```python
import json

with open("edgeatlas.jsonl", encoding="utf-8") as file:
    cases = [json.loads(line) for line in file]

for case in cases:
    if case["operation"] == "unicode.nfc":
        print(case["id"], repr(case["input"]["value"]),
              repr(case["expectations"][0]["value"]["value"]))
```

## Filter and run

```bash
python -m edgeatlas select --category DB --output sql-cases.jsonl
python -m edgeatlas run --operation net.chunked_body
```

[Python/pytest and JavaScript adapters](docs/en/INTEGRATION.md). SQL templates and dialects are in taxonomy/operations.json, also distributed with the release.

## Build and validate

Use CPython 3.12; Node.js 24 is needed for comparative research.

```bash
python -m pip install -r requirements.txt
python scripts/generate_seed.py
python scripts/generate_international.py
python scripts/generate_files_formats.py
python scripts/generate_database_protocols.py
python -m edgeatlas validate
python -m edgeatlas build --output dist
python -m edgeatlas verify --output dist
python scripts/build_catalog.py --archive dist/edgeatlas-catalog.zip
python -m unittest discover -s tests -v
npm ci --prefix research --ignore-scripts --no-audit --no-fund
node --test integrations/node.test.mjs
python research/run_comparison.py --output dist/comparison.json
```

The v0.4 tools run from a repository checkout; the data does not require installing a Python package.

[Data contract](docs/en/DATA.md) · [Profiles](docs/en/PROFILES.md) · [Quality policy](docs/en/QUALITY.md) · [Roadmap](ROADMAP.en.md) · [Contributing](CONTRIBUTING.en.md)

The original corpus is [CC0 1.0](LICENSES/CC0-1.0.txt); code and documentation are [MIT](LICENSE). No upstream datasets are redistributed in v0.4.0. Referenced standards remain under their respective terms.
