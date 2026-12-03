import hashlib
import json
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
VERSION = (ROOT / "VERSION").read_text(encoding="ascii").strip()
SCHEMA_VERSION = "0.7.0"


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


OPERATIONS = read_json(ROOT / "taxonomy" / "operations.json")
REFERENCES = read_json(ROOT / "sources" / "references.json")
SCHEMAS = {
    "0.1.0": read_json(ROOT / "schemas" / "case-0.1.0.json"),
    "0.2.0": read_json(ROOT / "schemas" / "case-0.2.0.json"),
    "0.3.0": read_json(ROOT / "schemas" / "case-0.3.0.json"),
    "0.4.0": read_json(ROOT / "schemas" / "case-0.4.0.json"),
    "0.5.0": read_json(ROOT / "schemas" / "case-0.5.0.json"),
    "0.6.0": read_json(ROOT / "schemas" / "case-0.6.0.json"),
    SCHEMA_VERSION: read_json(ROOT / "schemas" / "case.schema.json"),
}
DATASETS = read_json(ROOT / "sources" / "datasets.json")


def fingerprint(case):
    value = {"input": case["input"], "operation": case["operation"], "expectations": case["expectations"]}
    return hashlib.sha256(canonical(value).encode("ascii")).hexdigest()


def load_cases(root=ROOT):
    cases = []
    for path in sorted((root / "data").glob("*/*.jsonl")):
        with path.open(encoding="utf-8") as file:
            for number, line in enumerate(file, 1):
                try:
                    case = json.loads(line)
                    if case.get("category") != path.parent.name:
                        raise ValueError("category does not match shard")
                    cases.append(case)
                except (ValueError, AttributeError) as error:
                    raise ValueError(f"{path}:{number}: {error}") from error
    return cases


def byte_facts(case):
    values = {"input":case["input"],"expected":case["expectations"][0]["value"]}
    result = {}
    for key, value in values.items():
        if value["kind"] == "bytes_hex":
            raw = bytes.fromhex(value["value"])
            if raw.hex() != value["value"]:
                raise ValueError("noncanonical hex")
            result[key] = {"length":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
    return result


def validate_cases(cases, execute=True):
    from .reference import evaluate
    validators = {version: Draft202012Validator(schema) for version, schema in SCHEMAS.items()}
    for schema in SCHEMAS.values():
        Draft202012Validator.check_schema(schema)
    seen_ids, seen_hashes, seen_contracts = set(), set(), set()
    errors = []
    for case in cases:
        cid = case.get("id", "?") if isinstance(case, dict) else "?"
        try:
            validators[case["schema_version"]].validate(case)
            if cid in seen_ids:
                raise ValueError("duplicate ID")
            seen_ids.add(cid)
            if not cid.startswith(f"EA-{case['category']}-"):
                raise ValueError("ID/category mismatch")
            op = OPERATIONS[case["operation"]]
            expected = case["expectations"][0]
            if op["category"] != case["category"]:
                raise ValueError("operation/category mismatch")
            if any(expected[k] != op[k] for k in ("scope", "profile", "reference")):
                raise ValueError("expectation/operation mismatch")
            if case["provenance"]["reference"] != op["reference"] or op["reference"] not in REFERENCES:
                raise ValueError("missing reference")
            if case["schema_version"] in {"0.3.0","0.4.0","0.5.0","0.6.0","0.7.0"}:
                facts = byte_facts(case)
                if case.get("byte_facts",{}) != facts:
                    raise ValueError("binary length or SHA-256 mismatch")
            provenance = case["provenance"]
            if provenance["kind"] == "upstream":
                source = DATASETS.get(provenance["dataset"])
                if not source or source.get("approved") is not True or source.get("license") != case["license"]:
                    raise ValueError("unapproved dataset or incompatible SPDX license")
                if source.get("sha256") != provenance["source_sha256"] or not source.get("url") or not source.get("version") or not source.get("license_url") or not source.get("notice"):
                    raise ValueError("upstream source metadata mismatch")
            if any(not v.strip() for field in ("title", "description") for v in case[field].values()):
                raise ValueError("empty translation")
            contract = canonical({"input": case["input"], "operation": case["operation"], "profile": expected["profile"]})
            if contract in seen_contracts:
                raise ValueError("duplicate or conflicting input/operation/profile")
            seen_contracts.add(contract)
            digest = fingerprint(case)
            if digest in seen_hashes:
                raise ValueError("duplicate semantic fingerprint")
            seen_hashes.add(digest)
            if execute:
                obtained = evaluate(case)
                if canonical(obtained) != canonical(expected["value"]):
                    raise ValueError(f"expected {canonical(expected['value'])}, got {canonical(obtained)}")
        except Exception as error:
            errors.append(f"{cid}: {error}")
    if not cases:
        errors.append("empty corpus")
    return errors
