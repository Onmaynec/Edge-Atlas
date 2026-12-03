import collections
from contextlib import closing
import csv
import hashlib
import json
import sqlite3
from pathlib import Path

from .model import ROOT, VERSION, SCHEMA_VERSION, canonical, fingerprint, load_cases, read_json, validate_cases


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=True, indent=2, allow_nan=False, sort_keys=True)+"\n", encoding="utf-8", newline="\n")


def flat_row(case):
    return {
        "id": case["id"], "revision": case["revision"], "category": case["category"],
        "subcategory": case["subcategory"], "operation": case["operation"],
        "profile": case["expectations"][0]["profile"], "scope": case["expectations"][0]["scope"],
        "title_ru": case["title"]["ru"], "title_en": case["title"]["en"],
        "license": case["license"], "fingerprint": fingerprint(case), "case_json": canonical(case)
    }


def safe_csv(value):
    text = str(value)
    if text.startswith(("=", "+", "-", "@", "\t", "\r", "\n")):
        return "'" + text
    return text


def build_sqlite(path, cases, rows):
    if path.exists():
        path.unlink()
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript("""
        CREATE TABLE categories(id TEXT PRIMARY KEY, title_ru TEXT NOT NULL, title_en TEXT NOT NULL, available INTEGER NOT NULL);
        CREATE TABLE sources(id TEXT PRIMARY KEY, url TEXT NOT NULL, version TEXT NOT NULL);
        CREATE TABLE operations(id TEXT PRIMARY KEY, category_id TEXT NOT NULL REFERENCES categories(id), scope TEXT NOT NULL, profile TEXT NOT NULL, source_id TEXT NOT NULL REFERENCES sources(id));
        CREATE TABLE cases(id TEXT PRIMARY KEY, revision INTEGER NOT NULL CHECK(revision>0), category_id TEXT NOT NULL REFERENCES categories(id), subcategory TEXT NOT NULL, operation_id TEXT NOT NULL REFERENCES operations(id), license TEXT NOT NULL, status TEXT NOT NULL, fingerprint TEXT NOT NULL UNIQUE, input_json TEXT NOT NULL, case_json TEXT NOT NULL);
        CREATE TABLE case_texts(case_id TEXT NOT NULL REFERENCES cases(id), locale TEXT NOT NULL, title TEXT NOT NULL, description TEXT NOT NULL, PRIMARY KEY(case_id,locale));
        CREATE TABLE expectations(case_id TEXT PRIMARY KEY REFERENCES cases(id), scope TEXT NOT NULL, profile TEXT NOT NULL, assertion TEXT NOT NULL, value_json TEXT NOT NULL, source_id TEXT NOT NULL REFERENCES sources(id));
        CREATE TABLE case_sources(case_id TEXT NOT NULL REFERENCES cases(id), source_id TEXT NOT NULL REFERENCES sources(id), kind TEXT NOT NULL, PRIMARY KEY(case_id,source_id));
        CREATE TABLE case_tags(case_id TEXT NOT NULL REFERENCES cases(id), tag TEXT NOT NULL, PRIMARY KEY(case_id,tag));
        CREATE INDEX ix_cases_category ON cases(category_id,subcategory);
        CREATE INDEX ix_cases_operation ON cases(operation_id);
        CREATE INDEX ix_case_tags_tag ON case_tags(tag);
        CREATE INDEX ix_expectations_profile ON expectations(profile,scope);
        """)
        db.executemany("INSERT INTO categories VALUES(?,?,?,?)", [(c["id"],c["ru"],c["en"],int(c["available"])) for c in read_json(ROOT/"taxonomy/categories.json")])
        db.executemany("INSERT INTO sources VALUES(?,?,?)", [(k,v["url"],v["version"]) for k,v in read_json(ROOT/"sources/references.json").items()])
        db.executemany("INSERT INTO operations VALUES(?,?,?,?,?)", [(k,v["category"],v["scope"],v["profile"],v["reference"]) for k,v in read_json(ROOT/"taxonomy/operations.json").items()])
        for case,row in zip(cases,rows,strict=True):
            cid = case["id"]
            e = case["expectations"][0]
            db.execute("INSERT INTO cases VALUES(?,?,?,?,?,?,?,?,?,?)",(cid,case["revision"],case["category"],case["subcategory"],case["operation"],case["license"],case["status"],row["fingerprint"],canonical(case["input"]),row["case_json"]))
            db.executemany("INSERT INTO case_texts VALUES(?,?,?,?)",[(cid,lang,case["title"][lang],case["description"][lang]) for lang in ("ru","en")])
            db.execute("INSERT INTO expectations VALUES(?,?,?,?,?,?)",(cid,e["scope"],e["profile"],e["assertion"],canonical(e["value"]),e["reference"]))
            db.execute("INSERT INTO case_sources VALUES(?,?,?)",(cid,case["provenance"]["reference"],case["provenance"]["kind"]))
            db.executemany("INSERT INTO case_tags VALUES(?,?)",[(cid,tag) for tag in case["tags"]])


def build(output, commit=None):
    import pyarrow as pa
    import pyarrow.parquet as pq

    output = Path(output)
    cases = sorted(load_cases(), key=lambda c:c["id"])
    errors = validate_cases(cases)
    if errors:
        raise ValueError("\n".join(errors))
    output.mkdir(parents=True,exist_ok=True)
    names = {fmt: output/f"edgeatlas.{fmt}" for fmt in ("json","jsonl","csv","sqlite","parquet")}
    rows = [flat_row(case) for case in cases]
    write_json(names["json"],cases)
    names["jsonl"].write_text("".join(canonical(c)+"\n" for c in cases),encoding="utf-8",newline="\n")
    with names["csv"].open("w",encoding="utf-8",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows({k:safe_csv(v) for k,v in row.items()} for row in rows)
    build_sqlite(names["sqlite"],cases,rows)
    schema = pa.schema([(k,pa.int64() if k=="revision" else pa.string()) for k in rows[0]])
    pq.write_table(pa.Table.from_pylist(rows,schema=schema),names["parquet"],compression="zstd")
    manifest = {
        "dataset_version": VERSION, "schema_version": SCHEMA_VERSION, "source_commit": commit,
        "record_schema_versions":dict(collections.Counter(c["schema_version"] for c in cases)),
        "verified_cases":len(cases), "categories":dict(collections.Counter(c["category"] for c in cases)),
        "operations":dict(collections.Counter(c["operation"] for c in cases)),
        "scope":dict(collections.Counter(c["expectations"][0]["scope"] for c in cases)),
        "license":"CC0-1.0", "case_ids_sha256":hashlib.sha256("\n".join(c["id"] for c in cases).encode("ascii")).hexdigest(),
        "files":[{"name":path.name,"bytes":path.stat().st_size,"sha256":sha256(path)} for path in names.values()]
    }
    write_json(output/"manifest.json",manifest)
    (output/"LICENSE-CC0.txt").write_bytes((ROOT/"LICENSES/CC0-1.0.txt").read_bytes())
    (output/"SHA256SUMS").write_text("".join(f"{sha256(p)}  {p.name}\n" for p in [*names.values(),output/"manifest.json",output/"LICENSE-CC0.txt"]),encoding="ascii",newline="\n")
    verify(output)
    return manifest


def verify(output):
    import pyarrow.parquet as pq

    output = Path(output)
    manifest = read_json(output/"manifest.json")
    required = {f"edgeatlas.{fmt}" for fmt in ("json","jsonl","csv","sqlite","parquet")}
    if len(manifest["files"])!=len(required) or {a["name"] for a in manifest["files"]}!=required:
        raise ValueError("manifest must list exactly five supported artifacts")
    for artifact in manifest["files"]:
        path = output/artifact["name"]
        if path.stat().st_size!=artifact["bytes"] or sha256(path)!=artifact["sha256"]:
            raise ValueError(f"integrity mismatch: {path.name}")
    if manifest["dataset_version"]!=VERSION or manifest["schema_version"]!=SCHEMA_VERSION or manifest["license"]!="CC0-1.0":
        raise ValueError("manifest version or license mismatch")
    if (output/"LICENSE-CC0.txt").read_bytes()!=(ROOT/"LICENSES/CC0-1.0.txt").read_bytes():
        raise ValueError("license text mismatch")
    checksum_names = required | {"manifest.json","LICENSE-CC0.txt"}
    actual_checksums = (output/"SHA256SUMS").read_text(encoding="ascii").splitlines()
    expected_checksums = {f"{sha256(output/name)}  {name}" for name in checksum_names}
    if set(actual_checksums)!=expected_checksums or len(actual_checksums)!=len(expected_checksums):
        raise ValueError("SHA256SUMS mismatch")
    original = sorted(load_cases(),key=lambda c:c["id"])
    expected = [canonical(c) for c in original]
    def check(fmt,actual):
        if actual!=expected:
            raise ValueError(f"round-trip mismatch: {fmt}")
    check("json",[canonical(c) for c in read_json(output/"edgeatlas.json")])
    check("jsonl",[canonical(json.loads(line)) for line in (output/"edgeatlas.jsonl").read_text(encoding="utf-8").splitlines()])
    expected_rows = [flat_row(c) for c in original]
    with (output/"edgeatlas.csv").open(encoding="utf-8",newline="") as stream:
        csv_rows = list(csv.DictReader(stream))
        if csv_rows != [{k:safe_csv(v) for k,v in row.items()} for row in expected_rows]:
            raise ValueError("CSV index projection mismatch")
        check("csv",[canonical(json.loads(row["case_json"])) for row in csv_rows])
    table = pq.read_table(output/"edgeatlas.parquet")
    if table.to_pylist() != expected_rows:
        raise ValueError("Parquet index projection mismatch")
    check("parquet",[canonical(json.loads(item)) for item in table.column("case_json").to_pylist()])
    uri = (output/"edgeatlas.sqlite").resolve().as_uri()+"?mode=ro"
    with closing(sqlite3.connect(uri,uri=True)) as db:
        if db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)] or db.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("SQLite integrity check failed")
        check("sqlite",[canonical(json.loads(row[0])) for row in db.execute("SELECT case_json FROM cases ORDER BY id")])
        expected_sqlite = [(c["id"],c["category"],c["operation"],c["license"],fingerprint(c),canonical(c["input"])) for c in original]
        if db.execute("SELECT id,category_id,operation_id,license,fingerprint,input_json FROM cases ORDER BY id").fetchall()!=expected_sqlite:
            raise ValueError("SQLite case projection mismatch")
        expected_assertions = [(c["id"],c["expectations"][0]["scope"],c["expectations"][0]["profile"],canonical(c["expectations"][0]["value"])) for c in original]
        if db.execute("SELECT case_id,scope,profile,value_json FROM expectations ORDER BY case_id").fetchall()!=expected_assertions:
            raise ValueError("SQLite expectation projection mismatch")
        expected_texts = [(c["id"],lang,c["title"][lang],c["description"][lang]) for c in original for lang in ("en","ru")]
        if db.execute("SELECT case_id,locale,title,description FROM case_texts ORDER BY case_id,locale").fetchall()!=expected_texts:
            raise ValueError("SQLite text projection mismatch")
        for table_name,expected_count in (("cases",len(original)),("case_texts",len(original)*2),("expectations",len(original)),("case_sources",len(original)),("case_tags",sum(len(c["tags"]) for c in original))):
            if db.execute(f"SELECT count(*) FROM {table_name}").fetchone()[0]!=expected_count:
                raise ValueError(f"SQLite relation mismatch: {table_name}")
    if manifest["verified_cases"]!=len(original) or manifest["categories"]!=dict(collections.Counter(c["category"] for c in original)):
        raise ValueError("manifest count mismatch")
    if manifest["record_schema_versions"]!=dict(collections.Counter(c["schema_version"] for c in original)):
        raise ValueError("manifest record schema version mismatch")
    if manifest["operations"]!=dict(collections.Counter(c["operation"] for c in original)) or manifest["scope"]!=dict(collections.Counter(c["expectations"][0]["scope"] for c in original)):
        raise ValueError("manifest operation/scope mismatch")
    if manifest["case_ids_sha256"]!=hashlib.sha256("\n".join(c["id"] for c in original).encode("ascii")).hexdigest():
        raise ValueError("manifest ID mismatch")
    return len(original)
