"""Offline loader and test adapters for released EdgeAtlas datasets."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable, Iterator

__version__ = "0.7.0"
SUPPORTED_SCHEMAS = frozenset(f"0.{i}.0" for i in range(1,8))


class DatasetError(ValueError):
    """Malformed or incompatible corpus, or an integrity failure."""


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise DatasetError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise DatasetError(f"invalid JSON constant: {value}")


def _parse(text):
    return json.loads(text, object_pairs_hook=_pairs, parse_constant=_constant)


def _case(value):
    if not isinstance(value, dict):
        raise DatasetError("record must be an object")
    cid = value.get("id")
    if not isinstance(cid,str) or not re.fullmatch(r"EA-[A-Z]{2,3}-[0-9]{6}",cid):
        raise DatasetError("invalid case ID")
    schema = value.get("schema_version")
    if not isinstance(schema,str) or schema not in SUPPORTED_SCHEMAS:
        raise DatasetError(f"{cid}: unsupported schema {schema!r}")
    if value.get("introduced_in") != schema:
        raise DatasetError(f"{cid}: inconsistent record version")
    for field in ("category","operation"):
        if not isinstance(value.get(field),str) or not value[field]:
            raise DatasetError(f"{cid}: invalid {field}")
    if not cid.startswith(f"EA-{value['category']}-"):
        raise DatasetError(f"{cid}: category mismatch")
    tags=value.get("tags")
    if not isinstance(tags,list) or not all(isinstance(t,str) for t in tags):
        raise DatasetError(f"{cid}: invalid tags")
    expectations=value.get("expectations")
    if not isinstance(expectations,list) or len(expectations)!=1:
        raise DatasetError(f"{cid}: expected one contract")
    e=expectations[0]
    if not isinstance(e,dict) or any(not isinstance(e.get(k),str) for k in ("scope","profile","reference")) or e.get("assertion")!="equals":
        raise DatasetError(f"{cid}: invalid expectation")
    for item in (value.get("input"),e.get("value")):
        if not isinstance(item,dict) or set(item)!={"kind","value"} or not isinstance(item["kind"],str):
            raise DatasetError(f"{cid}: invalid typed value")
    return value


def _matches(case, *, category=None, operation=None, version=None, scope=None,
             profile=None, reference=None, tag=None, case_id=None):
    e=case["expectations"][0]
    return all(want is None or actual==want for actual,want in (
        (case["category"],category),(case["operation"],operation),(case["introduced_in"],version),
        (e["scope"],scope),(e["profile"],profile),(e["reference"],reference),(case["id"],case_id)
    )) and (tag is None or tag in case["tags"])


def iter_jsonl(path: str | Path, **filters) -> Iterator[dict[str,Any]]:
    """Read records in file order; validate structure, not reference semantics."""
    seen=set()
    with Path(path).open(encoding="utf-8") as handle:
        for index,line in enumerate(handle,1):
            try:
                case=_case(_parse(line))
                cid=case["id"]
                if cid in seen:
                    raise DatasetError(f"duplicate case ID: {cid}")
                seen.add(cid)
            except (TypeError,ValueError) as error:
                raise DatasetError(f"{path}:{index}: {error}") from error
            if _matches(case,**filters):
                yield case


def read_jsonl(path, **filters):
    return list(iter_jsonl(path,**filters))


def select_cases(cases: Iterable[dict], **filters):
    return sorted((c for c in cases if _matches(_case(c),**filters)),key=lambda c:c["id"])


def _canonical(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":"))


def check_case(case, evaluator: Callable[[dict],dict]):
    case=_case(case)
    expected=_canonical(case["expectations"][0]["value"])
    cid=case["id"]
    actual=evaluator(case)
    if expected!=_canonical(actual):
        raise AssertionError(f"{cid}: expected {expected}, got {_canonical(actual)}")
    return actual


def pytest_params(cases):
    import pytest
    return [pytest.param(case,id=case["id"]) for case in cases]


def _digest(path):
    digest=hashlib.sha256()
    size=0
    with path.open("rb") as handle:
        for block in iter(lambda:handle.read(1024*1024),b""):
            size+=len(block)
            digest.update(block)
    return size,digest.hexdigest()


@dataclass(frozen=True)
class Dataset:
    """Verified local release directory. No download or execution is performed."""
    path: Path
    version: str
    count: int

    @classmethod
    def open(cls, directory):
        root=Path(directory).resolve()
        manifest=_parse((root/"manifest.json").read_text(encoding="utf-8"))
        if not isinstance(manifest,dict) or not isinstance(manifest.get("dataset_version"),str) or manifest["dataset_version"] not in SUPPORTED_SCHEMAS:
            raise DatasetError("unsupported dataset version")
        if not isinstance(manifest.get("schema_version"),str) or manifest["schema_version"] not in SUPPORTED_SCHEMAS:
            raise DatasetError("unsupported manifest schema")
        count=manifest.get("verified_cases")
        if type(count) is not int or count<1 or not isinstance(manifest.get("files"),list):
            raise DatasetError("invalid manifest")
        entries=[f for f in manifest["files"] if isinstance(f,dict) and f.get("name")=="edgeatlas.jsonl"]
        if len(entries)!=1:
            raise DatasetError("manifest must describe edgeatlas.jsonl exactly once")
        entry=entries[0]
        size,digest=_digest(root/"edgeatlas.jsonl")
        if type(entry.get("bytes")) is not int or size!=entry["bytes"] or digest!=entry.get("sha256"):
            raise DatasetError("edgeatlas.jsonl integrity mismatch")
        return cls(root,manifest["dataset_version"],count)

    def iter_cases(self, **filters):
        # Counting and duplicate checking complete when the iterator is exhausted.
        n=0
        for case in iter_jsonl(self.path/"edgeatlas.jsonl"):
            n+=1
            if int(case["schema_version"].split(".")[1])>int(self.version.split(".")[1]):
                raise DatasetError(f"{case['id']}: record exceeds dataset version")
            if _matches(case,**filters):
                yield case
        if n!=self.count:
            raise DatasetError(f"record count mismatch: {n} != {self.count}")

    def select(self, **filters):
        return sorted(self.iter_cases(**filters),key=lambda c:c["id"])
