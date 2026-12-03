"""Reproduce the v0.5 contrast corpus from explicit construction rules."""
import argparse
import collections
import itertools
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from edgeatlas.model import ROOT, OPERATIONS, canonical, load_cases, validate_cases, byte_facts
from edgeatlas.reference import typed

VERSION = "0.5.0"
LEGACY = {"0.1.0", "0.2.0", "0.3.0", "0.4.0"}
DESCRIPTIONS = {
    "hangul": ("Алгоритмическая композиция и декомпозиция слогов хангыль.", "Algorithmic Hangul syllable composition and decomposition."),
    "escaped-string": ("JSON: экранированный и необработанный символ в строке.", "JSON: escaped versus literal string character."),
    "key-contrast": ("JSON: совпадение имён в одном объекте и независимые вложенные объекты.", "JSON: equal names in one object versus separate nested objects."),
    "uri-contrast": ("Строгий ASCII-профиль URI: позиция символа и percent-escape.", "Strict ASCII URI profile: character position and percent escape."),
    "sql-contrast": ("SQLite: сравнение параметров, NULL и типы хранения.", "SQLite: parameter comparison, NULL and storage classes."),
    "sql-null": ("Трёхзначная логика IN и NOT IN над целыми и NULL.", "Three-valued IN and NOT IN over integers and NULL."),
}


def generate(old):
    seen = {canonical([c["operation"], c["input"]["kind"], c["input"]["value"]]) for c in old}
    highest = collections.defaultdict(int)
    for c in old:
        highest[c["category"]] = max(highest[c["category"]], int(c["id"].rsplit("-", 1)[1]))
    cases = []

    def add(op, tag, kind, value, out_kind, expected):
        key = canonical([op, kind, value])
        if key in seen:
            return
        seen.add(key)
        meta = OPERATIONS[op]
        cat = meta["category"]
        highest[cat] += 1
        ru, en = DESCRIPTIONS[tag]
        label = repr(value)
        if len(label) > 85:
            label = label[:82] + "..."
        case = {
            "id": f"EA-{cat}-{highest[cat]:06d}", "revision": 1, "schema_version": VERSION,
            "category": cat, "subcategory": op.split(".")[1], "tags": ["research", tag],
            "title": {"ru": f"{ru} {label}", "en": f"{op}: {label}"},
            "description": {"ru": ru, "en": en},
            "input": typed(kind, value), "operation": op,
            "expectations": [{"scope": meta["scope"], "profile": meta["profile"], "reference": meta["reference"],
                              "assertion": "equals", "value": typed(out_kind, expected)}],
            "provenance": {"kind": "original", "method": "derived-fixture", "reference": meta["reference"]},
            "license": "CC0-1.0",
            "verification": {"status": "verified", "method": "explicit-expected-reference-check", "runtime": "CPython 3.12 / Unicode 15.0.0"},
            "status": "active", "risk": "ordinary", "introduced_in": VERSION
        }
        facts = byte_facts(case)
        if facts:
            case["byte_facts"] = facts
        cases.append(case)

    # Cover all initial Jamo, both vowel boundaries and representative final Jamo.
    # UAX #15 Hangul algorithm: S = SBase + (LIndex*21+VIndex)*28+TIndex.
    for l, v, t in itertools.product(range(19), (0, 10, 20), (0, 1, 27)):
        lv = chr(0xAC00 + (l*21+v)*28)
        composed = chr(ord(lv) + t)
        decomposed = chr(0x1100+l) + chr(0x1161+v) + (chr(0x11A7+t) if t else "")
        for form in ("nfc", "nfkc"):
            add("unicode."+form, "hangul", "unicode_text", decomposed, "unicode_text", composed)
            if t:
                add("unicode."+form, "hangul", "unicode_text", lv + chr(0x11A7+t), "unicode_text", composed)
        for form in ("nfd", "nfkd"):
            add("unicode."+form, "hangul", "unicode_text", composed, "unicode_text", decomposed)

    # JSON escape boundaries; only BMP scalar values, no surrogate-policy ambiguity.
    for cp in list(range(128)) + [0xA0, 0xE9, 0x300, 0x2028, 0x2029, 0xFEFF]:
        char = chr(cp)
        escaped = '"p\\u%04xq"' % cp
        add("json.decode_string", "escaped-string", "json_text", escaped, "text", "p"+char+"q")
        raw = '"p'+char+'q"'
        add("json.valid", "escaped-string", "json_text", raw, "boolean", cp >= 32 and char not in ('"', '\\'))
        name = json.dumps(char, ensure_ascii=True)
        other = '"\\u%04x"' % cp
        add("json.unique_keys", "key-contrast", "json_text", '{"outer":{'+name+':0,'+other+':1}}', "boolean", False)
        add("json.unique_keys", "key-contrast", "json_text", '[{'+name+':0},{'+other+':1}]', "boolean", True)

    # RFC-derived restricted URI profile, not WHATWG URL acceptance.
    allowed = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._~!$&'()*+,;=:@/-?"
    for cp in range(128):
        ch = chr(cp)
        for stem, tail in (("https://example.test/a", "b"), ("http://example.test/?q=a", "b"),
                           ("https://example.test/#a", "b")):
            # One fragment delimiter is permitted except in an existing fragment.
            permitted = ch in allowed or (ch == "#" and "#" not in stem)
            add("net.http_uri", "uri-contrast", "uri_text", stem+ch+tail, "boolean", permitted)
            add("net.http_uri", "uri-contrast", "uri_text", stem+"%"+f"{cp:02X}"+tail, "boolean", True)

    vals = [None, -9007199254740990, -65536, -257, -256, -255, -128, -127, -3, 3,
            127, 128, 255, 256, 257, 65535, 65536, 9007199254740990,
            "-0", "01", "1e2", " 0", "0 ", "A\u030a", "\u00c5", "ß", "SS"]
    def eq(a, b):
        return None if a is None or b is None else int(type(a) is type(b) and a == b)
    def rank(x):
        return 0 if x is None else 1 if isinstance(x, int) else 2
    for a, b in itertools.product(vals, repeat=2):
        equal = eq(a,b)
        less = None if a is None or b is None else int(rank(a)<rank(b) if rank(a)!=rank(b) else a<b)
        add("sql.compare", "sql-contrast", "sql_args", [a,b], "sql_rows", [[equal, int((a is None and b is None) or equal==1), less]])
    for a,b,c in itertools.product([None,-128,-127,127,128,255,256], repeat=3):
        comparisons = (eq(a,b),eq(a,c))
        result = 1 if 1 in comparisons else None if None in comparisons else 0
        add("sql.in_list", "sql-null", "sql_args", [a,b,c], "sql_rows", [[result,None if result is None else 1-result]])
    return cases


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    old = [c for c in load_cases() if c["introduced_in"] in LEGACY]
    cases = generate(old)
    errors = validate_cases(old + cases)
    if errors:
        raise SystemExit("\n".join(errors))
    expected_paths = set()
    for category in sorted({c["category"] for c in cases}):
        rows = [c for c in cases if c["category"] == category]
        for offset in range(0, len(rows), 50):
            path = ROOT/"data"/category/f"v050-{offset//50+1:03d}.jsonl"
            expected_paths.add(path)
            content = "".join(canonical(c)+"\n" for c in rows[offset:offset+50])
            if path.exists():
                if path.read_text(encoding="utf-8") != content:
                    raise SystemExit(f"Shard differs: {path}")
            elif args.write:
                path.write_text(content, encoding="utf-8", newline="\n")
            else:
                raise SystemExit(f"Missing shard: {path}")
    if set((ROOT/"data").glob("*/v050-*.jsonl")) != expected_paths:
        raise SystemExit("Unexpected research shard")
    print(f"Verified research: {len(cases)}; {dict(collections.Counter(c['category'] for c in cases))}; total={len(old)+len(cases)}")


if __name__ == "__main__":
    main()
