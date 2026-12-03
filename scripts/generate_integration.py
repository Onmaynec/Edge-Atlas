"""Reproduce v0.6 integration vectors from explicit boundary rules."""
import argparse
import collections
import itertools
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from edgeatlas.model import ROOT, OPERATIONS, canonical, load_cases, validate_cases, byte_facts
from edgeatlas.reference import typed

VERSION = "0.6.0"
LEGACY = {"0.1.0", "0.2.0", "0.3.0", "0.4.0", "0.5.0"}
DESCRIPTIONS = {
    "base64-pair": ("Base64: двухбайтовая группа и нулевые биты заполнения.", "Base64: two-byte group and zero padding bits."),
    "scalar-boundary": ("Границы Unicode scalar и точный порядок кодовых единиц.", "Unicode scalar boundaries and exact code unit order."),
    "integer-width": ("Граница двоичной разрядности целого числа.", "Binary integer width boundary."),
    "csv-pairs": ("CSV: два поля, кавычки, разделители и окончания строк.", "CSV: two fields, quoting, delimiters and record terminators."),
    "minor-unit": ("Точное преобразование целых минорных единиц.", "Exact conversion of integer minor units."),
    "coordinate-boundary": ("Десятичная точность у границ широты и долготы.", "Decimal precision near latitude and longitude boundaries."),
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
            "category": cat, "subcategory": op.split(".")[1], "tags": ["integration", tag],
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

    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
    for first, last in itertools.product((0, 3, 4, 63, 64, 255), range(256)):
        raw = bytes((first,last)).hex()
        indices = (first>>2, ((first&3)<<4)|(last>>4), (last&15)<<2)
        text = "".join(alphabet[i] for i in indices) + "="
        add("encoding.base64_encode","base64-pair","bytes_hex",raw,"base64_text",text)
        add("encoding.base64_decode","base64-pair","base64_text",text,"bytes_hex",raw)
        # Last sextet's two unused bits must be zero in the canonical profile.
        invalid = text[:2] + alphabet[indices[2]|1] + "="
        add("encoding.base64_decode","base64-pair","base64_text",invalid,"error","invalid_encoding")

    points = set()
    for edge in (0x00,0x7f,0x80,0x7ff,0x800,0xd7ff,0xd800,0xdfff,0xe000,0xfeff,0xffff,0x10000,
                 0x1ffff,0x20000,0x3ffff,0x40000,0x7ffff,0x80000,0xfffff,0x100000,0x10ffff):
        points.update(x for x in range(edge-2,edge+3) if 0<=x<=0x10ffff and not 0xd800<=x<=0xdfff)
    def utf8(cp):
        if cp<0x80:return bytes([cp])
        if cp<0x800:return bytes([0xc0|(cp>>6),0x80|(cp&63)])
        if cp<0x10000:return bytes([0xe0|(cp>>12),0x80|((cp>>6)&63),0x80|(cp&63)])
        return bytes([0xf0|(cp>>18),0x80|((cp>>12)&63),0x80|((cp>>6)&63),0x80|(cp&63)])
    for cp in sorted(points):
        # Use a second code point so the tests also detect endian/offset errors.
        text = chr(cp)+"Z"
        u16 = [cp] if cp<0x10000 else [0xd800+((cp-0x10000)>>10),0xdc00+((cp-0x10000)&1023)]
        u16.append(0x5a)
        values={"utf8":utf8(cp)+b"Z"}
        for order, suffix in (("little","le"),("big","be")):
            values["utf16"+suffix]=b"".join(v.to_bytes(2,order) for v in u16)
            values["utf32"+suffix]=cp.to_bytes(4,order)+(0x5a).to_bytes(4,order)
        for codec, raw in values.items():
            add("encoding."+codec+"_encode","scalar-boundary","unicode_text",text,"bytes_hex",raw.hex())
            add("encoding."+codec+"_decode","scalar-boundary","bytes_hex",raw.hex(),"unicode_text",text)

    for power in range(1,129):
        for delta, sign in itertools.product((-1,0,1),(-1,1)):
            n=sign*((1<<power)+delta)
            for op,lo,hi in (("number.int64_fits",-(1<<63),(1<<63)-1),
                             ("number.uint64_fits",0,(1<<64)-1),("number.safe_integer",-(1<<53)+1,(1<<53)-1)):
                add(op,"integer-width","integer",str(n),"boolean",lo<=n<=hi)

    fields=["","a","a,b",'a"b',"a\r","a\n","a\r\nb"," "," 0","=1+1","+0","-0","@x","é","李","😀"]
    def csv_field(value):
        return '"'+value.replace('"','""')+'"' if any(ch in value for ch in ',"\r\n') else value
    for a,b,ending in itertools.product(fields,fields,("\n","\r\n")):
        add("csv.rows","csv-pairs","csv_text",csv_field(a)+","+csv_field(b)+ending,"rows",[[a,b]])

    for power in range(1,25):
        for delta, sign, scale in itertools.product((-1,0,1),(-1,1),(0,2,3)):
            n=sign*(10**power+delta)
            digits=str(abs(n)).zfill(scale+1)
            expected=("-" if n<0 else "")+(digits[:-scale]+"."+digits[-scale:] if scale else digits)
            add(f"locale.minor_units_{scale}","minor-unit","integer",str(n),"decimal",expected)

    for precision, sign, delta, axis in itertools.product(range(1,24),(-1,1),(-1,0,1),(0,1)):
        max_value=90 if axis==0 else 180
        fixed=max_value*(10**precision)+delta
        raw=str(fixed).zfill(precision+1)
        value=("-" if sign<0 else "")+raw[:-precision]+"."+raw[-precision:]
        pair=[value,"0"] if axis==0 else ["0",value]
        add("geo.coordinates","coordinate-boundary","decimal_pair",pair,"boolean",delta<=0)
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
        for offset in range(0, len(rows), 100):
            path = ROOT/"data"/category/f"v060-{offset//100+1:03d}.jsonl"
            expected_paths.add(path)
            content = "".join(canonical(c)+"\n" for c in rows[offset:offset+100])
            if path.exists():
                if path.read_text(encoding="utf-8") != content:
                    raise SystemExit(f"Shard differs: {path}")
            elif args.write:
                path.write_text(content, encoding="utf-8", newline="\n")
            else:
                raise SystemExit(f"Missing shard: {path}")
    if set((ROOT/"data").glob("*/v060-*.jsonl")) != expected_paths:
        raise SystemExit("Unexpected integration shard")
    print(f"Verified integration: {len(cases)}; {dict(collections.Counter(c['category'] for c in cases))}; total={len(old)+len(cases)}")


if __name__ == "__main__":
    main()
