import argparse
import collections
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from edgeatlas.model import ROOT, OPERATIONS, canonical, validate_cases
from edgeatlas.reference import typed

VERSION = "0.2.0"
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
cases = []
counters = collections.Counter()
DESCRIPTIONS = {
    "encoding.utf8_encode": ("Кодирование скалярных значений в UTF-8 без добавления BOM.", "Encode scalar values as UTF-8 without an added BOM."),
    "encoding.utf8_decode": ("Строгое декодирование UTF-8; BOM остаётся кодовой точкой, повреждённый ввод отклоняется.", "Strict UTF-8 decoding; preserve BOM as a code point and reject malformed input."),
    "encoding.utf16le_encode": ("Кодирование UTF-16LE с явным порядком байтов, без добавления BOM.", "Encode UTF-16LE with explicit byte order and no added BOM."),
    "encoding.utf16be_encode": ("Кодирование UTF-16BE с явным порядком байтов, без добавления BOM.", "Encode UTF-16BE with explicit byte order and no added BOM."),
    "encoding.utf16le_decode": ("Строгое декодирование UTF-16LE с явным порядком байтов.", "Strict UTF-16LE decoding with explicit byte order."),
    "encoding.utf16be_decode": ("Строгое декодирование UTF-16BE с явным порядком байтов.", "Strict UTF-16BE decoding with explicit byte order."),
    "encoding.base64_encode": ("Каноническая Base64 RFC 4648, стандартный алфавит и дополнение.", "Canonical padded RFC 4648 Base64 with the standard alphabet."),
    "encoding.base64_decode": ("Строгий профиль Base64: канонический алфавит, дополнение и нулевые pad bits.", "Strict Base64 profile: canonical alphabet, padding and zero pad bits."),
    "name.display_allowed": ("Политика транспортировки отображаемого имени, не проверка реального имени.", "Display-name transport policy, not validation of a real person's name."),
    "name.display_nfc": ("Композиция NFC без изменения пробелов, пунктуации или порядка частей имени.", "NFC composition without altering whitespace, punctuation or name order."),
    "geo.coordinates": ("Проверка двух десятичных строк: широта ±90, долгота ±180 включительно.", "Validate two decimal strings: latitude ±90 and longitude ±180 inclusive."),
    "geo.postal_us": ("Демонстрационный синтаксис ZIP: пять ASCII-цифр, необязательно дефис и четыре цифры.", "Demonstration ZIP syntax: five ASCII digits, optional hyphen and four digits."),
    "geo.postal_ca": ("Демонстрационный синтаксис A9A 9A9, не реестр почтовых адресов.", "Demonstration A9A 9A9 syntax, not a postal-address registry."),
    "geo.postal_jp": ("Демонстрационный синтаксис 999-9999, не реестр адресов.", "Demonstration 999-9999 syntax, not an address registry."),
    "locale.decimal_dot": ("Строгий ASCII-формат десятичного числа с точкой, без группировки.", "Strict ASCII decimal format with a dot and no grouping."),
    "locale.decimal_comma": ("Строгий ASCII-формат десятичного числа с запятой, без группировки.", "Strict ASCII decimal format with a comma and no grouping."),
    "locale.minor_units_0": ("Целые младшие единицы, фиксированная шкала 0.", "Integer minor units, fixed scale 0."),
    "locale.minor_units_2": ("Целые младшие единицы, фиксированная шкала 2.", "Integer minor units, fixed scale 2."),
    "locale.minor_units_3": ("Целые младшие единицы, фиксированная шкала 3.", "Integer minor units, fixed scale 3."),
}


def add(op, tag, ru, en, kind, value, result_kind, expected, derived=False):
    meta = OPERATIONS[op]
    cat = meta["category"]
    counters[cat] += 1
    desc = DESCRIPTIONS[op]
    cases.append({
        "id": f"EA-{cat}-{counters[cat]:06d}", "revision": 1, "schema_version": VERSION,
        "category": cat, "subcategory": op.split(".")[1], "tags": [tag],
        "title": {"ru": ru, "en": en}, "description": {"ru": desc[0], "en": desc[1]},
        "input": typed(kind, value), "operation": op,
        "expectations": [{"scope": meta["scope"], "profile": meta["profile"], "assertion": "equals", "value": typed(result_kind, expected), "reference": meta["reference"]}],
        "provenance": {"kind": "original", "method": "derived-fixture" if derived else "authored-fixture", "reference": meta["reference"]},
        "license": "CC0-1.0", "verification": {"status": "verified", "method": "explicit-expected-reference-check", "runtime": "CPython 3.12 / Unicode 15.0.0"},
        "status": "active", "risk": "ordinary", "introduced_in": VERSION,
    })


def scalar_utf8(n):
    if n < 128:
        return bytes([n]).hex()
    if n < 2048:
        return bytes([0xc0 | (n >> 6), 0x80 | (n & 63)]).hex()
    if n < 65536:
        return bytes([0xe0 | (n >> 12), 0x80 | ((n >> 6) & 63), 0x80 | (n & 63)]).hex()
    return bytes([0xf0 | (n >> 18), 0x80 | ((n >> 12) & 63), 0x80 | ((n >> 6) & 63), 0x80 | (n & 63)]).hex()


def scalar_utf16(n, order):
    units = [n] if n < 65536 else [0xd800 + ((n - 65536) >> 10), 0xdc00 + ((n - 65536) & 1023)]
    result = []
    for u in units:
        hi, lo = u >> 8, u & 255
        result.extend([lo, hi] if order == "le" else [hi, lo])
    return bytes(result).hex()


def encoding_cases():
    scalars = sorted({
        0,1,9,10,13,31,32,33,45,48,65,90,97,122,126,127,128,129,160,169,173,191,192,223,233,255,256,
        0x301,0x34f,0x3a9,0x410,0x451,0x5d0,0x627,0x660,0x7fe,0x7ff,0x800,0x801,0x905,0xe01,0x1100,
        0x200b,0x200d,0x2028,0x2029,0x202e,0x2060,0x20ac,0x3042,0x4e00,0x9fff,0xac00,0xd7fe,0xd7ff,
        0xe000,0xe001,0xf8ff,0xfdd0,0xfdef,0xfe0f,0xfeff,0xfffd,0xfffe,0xffff,0x10000,0x10001,0x103ff,
        0x10400,0x1d11e,0x1f1ea,0x1f600,0x1f680,0x1fffe,0x1ffff,0x20000,0x2ffff,0x3ffff,0x10fffd,0x10fffe,0x10ffff
    })
    for n in range(256):
        raw = f"{n:02x}"
        valid = n < 128
        add("encoding.utf8_decode", "single-byte-exhaustive", f"Одиночный байт 0x{raw}", f"Single byte 0x{raw}", "bytes_hex", raw, "unicode_text" if valid else "error", chr(n) if valid else "invalid_encoding", True)
    for n in scalars:
        name = f"U+{n:04X}"
        for codec, raw in (("utf8", scalar_utf8(n)), ("utf16le", scalar_utf16(n, "le")), ("utf16be", scalar_utf16(n, "be"))):
            add("encoding." + codec + "_encode", "scalar-boundary", f"{name} → {codec}", f"{name} → {codec}", "unicode_text", chr(n), "bytes_hex", raw, True)
            if codec != "utf8" or n >= 128:
                add("encoding." + codec + "_decode", "scalar-boundary", f"{codec} → {name}", f"{codec} → {name}", "bytes_hex", raw, "unicode_text", chr(n), True)
    sequences = [("", "", "", ""), ("A\0B", "410042", "410000004200", "004100000042"), ("e\u0301", "65cc81", "65000103", "00650301"), ("👩‍💻", "f09f91a9e2808df09f92bb", "3dd869dc0d203dd8bbdc", "d83ddc69200dd83ddcbb"), ("\ufeffA", "efbbbf41", "fffe4100", "feff0041"), ("\r\n", "0d0a", "0d000a00", "000d000a")]
    for value, utf8, le, be in sequences:
        for codec, raw in (("utf8", utf8), ("utf16le", le), ("utf16be", be)):
            for direction, kind, inp, rk, out in (("encode", "unicode_text", value, "bytes_hex", raw), ("decode", "bytes_hex", raw, "unicode_text", value)):
                add(f"encoding.{codec}_{direction}", "sequence", f"Последовательность {raw or 'empty'}", f"Sequence {raw or 'empty'}", kind, inp, rk, out)
    malformed = ["c080","c1bf","e08080","e09fbf","f0808080","f08fbfbf","eda080","edbfbf","f4908080","f5808080","f7808080","f880808080","fc8080808080","e282","f09f","f09f98","c241","e241a1","e28241","f0418080","f0904180","f0908041","61ff62","8080","bf7f","efbb","c2c2","ed9f","f48f","f48fbf","c28080","e0a08080","f090808080"]
    for raw in malformed:
        add("encoding.utf8_decode", "malformed", f"Невалидный UTF-8 {raw}", f"Malformed UTF-8 {raw}", "bytes_hex", raw, "error", "invalid_encoding")
    for units in ([0xd800], [0xdbff], [0xdc00], [0xdfff], [0xd800,0x41], [0x41,0xdc00], [0xdc00,0xd800], [0xd800,0xd800], [0xdc00,0xdc00], [0xd800,0xdc00,0xd800]):
        for order in ("le","be"):
            raw = b"".join(u.to_bytes(2, "little" if order=="le" else "big") for u in units).hex()
            add(f"encoding.utf16{order}_decode", "malformed", f"Невалидная пара {raw}", f"Malformed pair {raw}", "bytes_hex", raw, "error", "invalid_encoding")
    for order in ("le","be"):
        for raw in ("00","ff","004100","fffe00"):
            add(f"encoding.utf16{order}_decode", "odd-length", f"Нечётное число байтов {raw}", f"Odd byte count {raw}", "bytes_hex", raw, "error", "invalid_encoding")
    for n in range(256):
        raw = f"{n:02x}"
        encoded = ALPHABET[n >> 2] + ALPHABET[(n & 3) << 4] + "=="
        add("encoding.base64_encode", "one-byte-exhaustive", f"Base64 байта 0x{raw}", f"Base64 of byte 0x{raw}", "bytes_hex", raw, "base64_text", encoded, True)
        add("encoding.base64_decode", "one-byte-exhaustive", f"Base64 {encoded}", f"Base64 {encoded}", "base64_text", encoded, "bytes_hex", raw, True)
    for n in range(0,256,4):
        bad = ALPHABET[n >> 2] + ALPHABET[1] + "=="
        add("encoding.base64_decode", "nonzero-pad-bits", f"Ненулевые pad bits {bad}", f"Nonzero pad bits {bad}", "base64_text", bad, "error", "invalid_encoding", True)
    for raw, enc in [("", ""), ("0000","AAA="), ("ffff","//8="), ("ffffff","////"), ("666f","Zm8="), ("666f6f","Zm9v"), ("666f6f62","Zm9vYg=="), ("666f6f6261","Zm9vYmE="), ("666f6f626172","Zm9vYmFy"), ("00ff80","AP+A")]:
        add("encoding.base64_encode","multi-byte",f"Base64 {raw or 'empty'}",f"Base64 {raw or 'empty'}","bytes_hex",raw,"base64_text",enc)
        add("encoding.base64_decode","multi-byte",f"Base64 {enc or 'empty'}",f"Base64 {enc or 'empty'}","base64_text",enc,"bytes_hex",raw)
    for value in ("A","AA","AAA","A===","====","AA=","AAAA=","AA===","AA==\n"," AA==","A A==","AA==AA==","-w==","_w==","ABCD!","é===","Zm9=","//9="):
        add("encoding.base64_decode", "malformed", f"Неканонический ввод {value!r}", f"Noncanonical input {value!r}", "base64_text", value, "error", "invalid_encoding")


def names():
    valid = ["А","李","محمد","Nguyễn","A. B.","Anne-Marie","O’Example","O'Example","de la Cruz","van der Meer","示例 太郎","홍 길동","𐐀𐐨","A\u0301","أحمد","A B  C","  Example  ","M·N","S.\u00a0T.","א ב","नमूना","ตัวอย่าง","ተምሳሌት","Иван Иванович Тестов","A_B","A/B","名称😀","A\u200dB","A\u200cB"]
    invalid = [""," ","\t","\n","\r","\0","\u00a0","\u2003","A\nB","A\rB","A\tB","A\0B","A\u0085B","A\u007fB","A\u2028B","A\u2029B","\x01Example","Example\x1f"]
    for value in valid + invalid:
        add("name.display_allowed","synthetic-name",f"Отображаемое имя {value!r}",f"Display name {value!r}","text",value,"boolean",value in valid)
    for value, out in [("A\u0301","Á"),("e\u0301","é"),("N\u0303","Ñ"),("o\u0308","ö"),("И\u0306","Й"),("Е\u0308","Ё"),("u\u0308","ü"),("C\u0327","Ç"),("  e\u0301  ","  é  "),("A-B","A-B"),("ﬁ","ﬁ"),("Ａ","Ａ"),("王","王"),("de  la","de  la"),("O’X","O’X"),("👩‍💻","👩‍💻")]:
        add("name.display_nfc","synthetic-name",f"NFC имени {value!r}",f"Name NFC {value!r}","text",value,"text",out)


def geography():
    coordinates = [
        ("0","0",True),("90","180",True),("-90","-180",True),("90.000","-180.000",True),("89.999999","179.999999",True),
        ("90.0000000000000000000000000000000000001","0",False),("90.0000001","0",False),("-90.0000001","0",False),("0","180.0000001",False),("0","-180.0000001",False),
        ("+0","-0",True),("00090","000180",True),("45.1234567890123456789","-179.9999999999999999999",True),
        ("NaN","0",False),("Infinity","0",False),("0","-Infinity",False),("1e1","0",False),(" 1","2",False),
        ("1","2 ",False),("1,2","3",False),("１","2",False),("1.","0",False),(".5","0",False),("","0",False),
        ("+","0",False),("90","180.1",False),("91","-181",False),("180","90",False),("-0.000","0.000",True)
    ]
    for lat,lon,ok in coordinates:
        add("geo.coordinates","coordinates",f"Координаты {lat!r}, {lon!r}",f"Coordinates {lat!r}, {lon!r}","decimal_pair",[lat,lon],"boolean",ok)
    postal = {
        "us": (["00000","01234","99999","01234-0000","99999-9999"],["1234","123456","ABCDE","12345-123","12345-12345","12345 6789","１２３４５","12345 ","+1234",""]),
        "ca": (["A0A 0A0","Z9Z 9Z9","X1X 1X1","B2B 2B2"],["a0a 0a0","A0A0A0","A0A-0A0","A0A  0A0","0A0 A0A","A０A 0A0","A0A 0A"," A0A 0A0","A0A\u00a00A0",""]),
        "jp": (["000-0000","012-3456","999-9999"],["1234567","12-3456","123-456","1234-5678","１２３-４５６７","123−4567","123 4567","123-4567 ","〒123-4567",""])
    }
    for country,(valid,invalid) in postal.items():
        for value in valid+invalid:
            add("geo.postal_"+country,"synthetic-postal",f"{country.upper()} {value!r}",f"{country.upper()} {value!r}","text",value,"boolean",value in valid)


def locales():
    valid = [("0","0"),("-0","0"),("+0","0"),("00012","12"),("00012.3400","12.34"),("-00012.3400","-12.34"),("+1.20","1.2"),("0.001","0.001"),("999999999999999999999.999","999999999999999999999.999"),("1.0","1"),("-0.000","0"),("000.0100","0.01"),("123456789","123456789")]
    invalid = [""," "," 1","1 ","1_000","1 000","1\u00a0000","1e3","NaN","Infinity","１","1.",".1","+","--1","1.2.3","1,234.56","١٢٣"]
    for sep, op in ((".", "locale.decimal_dot"),(",", "locale.decimal_comma")):
        for inp, out in valid:
            value = inp.replace(".",sep)
            add(op,"decimal-syntax",f"Десятичная строка {value!r}",f"Decimal string {value!r}","text",value,"decimal",out)
        for inp in invalid + ["2,5"]:
            value = inp.translate(str.maketrans(".,",",.")) if sep=="," else inp
            add(op,"decimal-syntax",f"Отклонение {value!r}",f"Rejected {value!r}","text",value,"error","invalid_format")
    for scale, rows in [(0,[("0","0"),("1","1"),("-1","-1"),("100","100"),("9007199254740993","9007199254740993")]),(2,[("0","0.00"),("1","0.01"),("-1","-0.01"),("9","0.09"),("10","0.10"),("99","0.99"),("100","1.00"),("-100","-1.00"),("101","1.01"),("123456789","1234567.89"),("9007199254740993","90071992547409.93"),("-0","0.00")]),(3,[("0","0.000"),("1","0.001"),("-1","-0.001"),("999","0.999"),("1000","1.000"),("1001","1.001"),("-10000","-10.000"),("9007199254740993","9007199254740.993")])]:
        for value,out in rows:
            add(f"locale.minor_units_{scale}","minor-units",f"Шкала {scale}: {value}",f"Scale {scale}: {value}","integer",value,"decimal",out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write",action="store_true")
    args = parser.parse_args()
    encoding_cases()
    names()
    geography()
    locales()
    errors = validate_cases(cases)
    if errors:
        print("\n".join(errors),file=sys.stderr)
        return 1
    for cat in sorted(counters):
        subset = [case for case in cases if case["category"]==cat]
        paths = set()
        for start in range(0,len(subset),50):
            path = ROOT/"data"/cat/f"{start//50+1:03d}.jsonl"
            paths.add(path)
            content = "".join(canonical(c)+"\n" for c in subset[start:start+50])
            if args.write:
                path.parent.mkdir(parents=True,exist_ok=True)
                if path.exists() and path.read_text(encoding="utf-8") != content:
                    raise SystemExit(f"Refusing overwrite: {path}")
                path.write_text(content,encoding="utf-8",newline="\n")
            elif not path.exists() or path.read_text(encoding="utf-8") != content:
                raise SystemExit(f"Shard differs: {path}")
        if set((ROOT/"data"/cat).glob("[0-9][0-9][0-9].jsonl")) != paths:
            raise SystemExit(f"Unexpected shard: {cat}")
    print(f"Verified international: {len(cases)}; {dict(counters)}")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
