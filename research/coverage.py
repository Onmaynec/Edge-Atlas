"""Case-level research coverage, separate from conformance claims."""
import collections


def build_coverage(cases, report):
    by_id = {c["id"]: c for c in cases}
    if len(by_id) != len(cases):
        raise ValueError("duplicate corpus ID")
    # Explicit comparisons are against the defined contract; observations are not.
    matrices = {
        "node": ("node_results", "comparison"),
        "postgresql": ("postgresql_results", "comparison"),
        "uri_parsers": ("uri_observations", "observation"),
        "json_parsers": ("json_key_observations", "observation"),
        "http_headers": ("http_response_observations", "observation"),
        "binary64": ("decimal_results", "observation"),
    }
    outcomes = collections.defaultdict(dict)
    for name, (key, kind) in matrices.items():
        seen = set()
        for row in report[key]:
            cid = row["id"]
            if cid not in by_id or cid in seen:
                raise ValueError(f"{name}: unknown or repeated ID {cid}")
            seen.add(cid)
            if kind == "comparison":
                c = by_id[cid]
                if row["operation"] != c["operation"] or row["expected"] != c["expectations"][0]["value"]["value"]:
                    raise ValueError(f"{name}: contract mismatch for {cid}")
                if row["status"] not in ("match","mismatch"):
                    raise ValueError(f"{name}: invalid outcome for {cid}")
                outcomes[cid][name] = row["status"]
            else:
                outcomes[cid][name] = "observed"
    groups = {}
    category_counts = collections.defaultdict(collections.Counter)
    version_counts = collections.defaultdict(collections.Counter)
    uncovered = []
    mismatch_ids = []
    for c in sorted(cases, key=lambda c: c["id"]):
        cid = c["id"]
        e = c["expectations"][0]
        key = (c["operation"],e["profile"],e["scope"],e["reference"])
        group = groups.setdefault(key, {
            "operation": key[0], "profile": key[1], "scope": key[2], "reference": key[3],
            "cases": 0, "peer_compared": 0, "observed": 0,
            "reference_only_ids": [], "matrix": {name: collections.Counter() for name in matrices},
        })
        group["cases"] += 1
        row = outcomes[cid]
        if any(v in ("match","mismatch") for v in row.values()):
            group["peer_compared"] += 1
        else:
            group["reference_only_ids"].append(cid)
            uncovered.append(cid)
        if "observed" in row.values():
            group["observed"] += 1
        if "mismatch" in row.values():
            mismatch_ids.append(cid)
        for counts in (category_counts[c["category"]],version_counts[c["introduced_in"]]):
            counts["cases"] += 1
            counts["peer_compared" if any(v in ("match","mismatch") for v in row.values()) else "reference_only"] += 1
            counts["observed"] += int("observed" in row.values())
            counts["mismatched"] += int("mismatch" in row.values())
            counts[e["scope"]] += 1
        for name in matrices:
            group["matrix"][name][row.get(name,"not_applicable")] += 1
    return {
        "format_version": "1.1.0",
        "dataset_version": report["dataset_version"],
        "environment": report["environment"],
        "corpus_cases": len(cases),
        "peer_compared_cases": len(cases)-len(uncovered),
        "reference_only_cases": len(uncovered),
        "reference_only_ids": uncovered,
        "mismatch_ids": mismatch_ids,
        "matrix": [groups[key] for key in sorted(groups)],
        "by_category": dict(sorted(category_counts.items())),
        "by_introduced_in": dict(sorted(version_counts.items())),
        "note": "reference_only means no explicit peer comparison; observations may exist. Coverage is not standards completeness."
    }
