# EdgeAtlas architecture

Single source of truth: JSONL shards in data/ and taxonomy/ and sources/ registries. scripts/generate_seed.py reproduces the initial corpus; edgeatlas/model.py validates it; edgeatlas/reference.py evaluates fixed operations only; edgeatlas/export.py produces and round-trips five equivalent exports. research/ stores experiments separately.

SQLite is a derived artifact, not an independently edited database. Release exports are not committed into Git history. GitHub Actions builds from a specific commit, verifies the artifacts and publishes a thematic release.

Future versions add licensed sources, provenance packages, binary fixtures with SHA-256 and safe limits, a bilingual static GitHub Pages catalog and SDKs. Twelve categories, a stable 1.x contract and 100,000+ distinct verified cases are long-term goals; unverified variants are not counted.


v0.2.0: scripts/generate_international.py reproduces the international corpus, edgeatlas/international.py evaluates new operations, and scripts/build_catalog.py builds the offline catalog and Pages package. Both record schema generations are retained.

In v0.3.0, `scripts/generate_files_formats.py` adds new shards; `edgeatlas/files_formats.py` evaluates file and format profiles. Three schema generations are retained.

v0.4.0: `edgeatlas/database_protocols.py` evaluates SQL templates in SQLite :memory: and lexical network profiles; `scripts/generate_database_protocols.py` reproduces new shards. Four schema generations are retained.
