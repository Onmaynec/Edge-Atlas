<div align="center">
  <img src="assets/logo.svg" width="92" alt="EdgeAtlas">

  <h1>EdgeAtlas</h1>
  <p>Open edge cases for reliable data processing.</p>

  [Русский](README.md) · [Releases](https://github.com/Onmaynec/Edge-Atlas/releases) · [Documentation](docs/en/) · [Research](research/FIRST-COMPARISON.en.md)
</div>

EdgeAtlas is a versioned corpus of small, reproducible edge cases: unusual Unicode text, numeric boundaries, invalid dates, JSON syntax and CSV records. Each case records exact input, operation, expected result, applicability profile and provenance.

## v0.2.0

| Category | Cases |
|---|---:|
| Unicode | 88 |
| Numbers | 68 |
| Dates and time | 74 |
| JSON and CSV | 87 |
| Encodings | 1,437 |
| Names | 63 |
| Addresses and geography | 71 |
| Localization | 89 |
| **Total** | 1,977 |

33 operations across 8 of 12 categories. All 317 prior records remain unchanged; new cases include exhaustive single-byte UTF-8 and Base64 vectors, scalar boundaries and strict decoders. This is not an exhaustive conformance suite.

[International profiles](docs/en/INTERNATIONAL.md) · [New experiment](research/INTERNATIONAL-COMPARISON.en.md) · [Local and GitHub Pages catalog](docs/en/CATALOG.md)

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

## Build and validate

Use CPython 3.12; Node.js 24 is needed for comparative research.

```bash
python -m pip install -r requirements.txt
python scripts/generate_seed.py
python scripts/generate_international.py
python -m edgeatlas validate
python -m edgeatlas build --output dist
python -m edgeatlas verify --output dist
python scripts/build_catalog.py --archive dist/edgeatlas-catalog.zip
python -m unittest discover -s tests -v
python research/run_comparison.py --output dist/comparison.json
```

The v0.2 tools run from a repository checkout; the data does not require installing a Python package.

[Data contract](docs/en/DATA.md) · [Profiles](docs/en/PROFILES.md) · [Quality policy](docs/en/QUALITY.md) · [Roadmap](ROADMAP.en.md) · [Contributing](CONTRIBUTING.en.md)

The original corpus is [CC0 1.0](LICENSES/CC0-1.0.txt); code and documentation are [MIT](LICENSE). No upstream datasets are redistributed in v0.2.0. Referenced standards remain under their respective terms.
