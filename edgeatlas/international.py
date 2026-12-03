import base64
import binascii
import decimal
import re
import unicodedata


def evaluate_international(operation, kind, value):
    from .reference import typed

    if kind == "bytes_hex" and not re.fullmatch(r"(?:[0-9a-f]{2})*", value):
        raise ValueError("canonical lowercase hex bytes required")
    if operation.startswith("encoding."):
        codec, direction = operation.split(".")[1].rsplit("_", 1)
        if codec == "base64":
            if direction == "encode" and kind == "bytes_hex":
                return typed("base64_text", base64.b64encode(bytes.fromhex(value)).decode("ascii"))
            if direction == "decode" and kind == "base64_text":
                try:
                    raw = base64.b64decode(value, validate=True)
                    if base64.b64encode(raw).decode("ascii") != value:
                        raise ValueError("noncanonical base64")
                    return typed("bytes_hex", raw.hex())
                except (ValueError, binascii.Error):
                    return typed("error", "invalid_encoding")
        else:
            codecs = {"utf8": "utf-8", "utf16le": "utf-16-le", "utf16be": "utf-16-be", "utf32le": "utf-32-le", "utf32be": "utf-32-be"}
            if direction == "encode" and kind == "unicode_text":
                try:
                    return typed("bytes_hex", value.encode(codecs[codec], "strict").hex())
                except UnicodeEncodeError:
                    return typed("error", "invalid_encoding")
            if direction == "decode" and kind == "bytes_hex":
                try:
                    return typed("unicode_text", bytes.fromhex(value).decode(codecs[codec], "strict"))
                except UnicodeDecodeError:
                    return typed("error", "invalid_encoding")
    if operation == "name.display_allowed" and kind == "text":
        return typed("boolean", bool(value.strip()) and all(unicodedata.category(c) not in {"Cc", "Cs", "Zl", "Zp"} for c in value))
    if operation == "name.display_nfc" and kind == "text":
        return typed("text", unicodedata.normalize("NFC", value))
    if operation == "geo.coordinates" and kind == "decimal_pair":
        result = all(re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?", v) for v in value)
        return typed("boolean", bool(result and -90 <= decimal.Decimal(value[0]) <= 90 and -180 <= decimal.Decimal(value[1]) <= 180))
    postal = {"geo.postal_us": r"[0-9]{5}(?:-[0-9]{4})?", "geo.postal_ca": r"[A-Z][0-9][A-Z] [0-9][A-Z][0-9]", "geo.postal_jp": r"[0-9]{3}-[0-9]{4}"}
    if operation in postal and kind == "text":
        return typed("boolean", bool(re.fullmatch(postal[operation], value)))
    if operation in {"locale.decimal_dot", "locale.decimal_comma"} and kind == "text":
        separator = "." if operation.endswith("dot") else ","
        if not re.fullmatch(r"[+-]?[0-9]+(?:" + re.escape(separator) + r"[0-9]+)?", value):
            return typed("error", "invalid_format")
        number = decimal.Decimal(value.replace(separator, "."))
        result = format(number, "f")
        if "." in result:
            result = result.rstrip("0").rstrip(".")
        return typed("decimal", result if number else "0")
    if operation.startswith("locale.minor_units_") and kind == "integer":
        scale = int(operation[-1])
        if scale not in {0, 2, 3} or not re.fullmatch(r"-?(?:0|[1-9][0-9]*)", value):
            raise ValueError("invalid minor-unit input")
        digits = value.lstrip("-").zfill(scale + 1)
        result = digits[:-scale] + "." + digits[-scale:] if scale else digits
        return typed("decimal", ("-" if value.startswith("-") and int(value) else "") + result)
    raise ValueError(f"unsupported international operation/input pair: {operation}/{kind}")
