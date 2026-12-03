import csv
import datetime
import decimal
import io
import json
import re
import unicodedata


def typed(kind, value):
    return {"kind": kind, "value": value}


def reject_constant(token):
    raise ValueError(f"not a JSON number: {token}")


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate object name")
        result[key] = value
    return result


def json_parse(text, unique=False):
    return json.loads(text, parse_constant=reject_constant, object_pairs_hook=unique_pairs if unique else None)


def valid_gregorian(text):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        return False
    try:
        datetime.date(*map(int, text.split("-")))
        return True
    except ValueError:
        return False


def valid_timestamp(text):
    match = re.fullmatch(r"([0-9]{4}-[0-9]{2}-[0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})(?:\.[0-9]+)?(Z|[+-][0-9]{2}:[0-9]{2})", text)
    if not match:
        return False
    date, hour, minute, second, zone = match.groups()
    if not valid_gregorian(date) or int(hour) > 23 or int(minute) > 59 or int(second) > 59:
        return False
    return zone == "Z" or int(zone[1:3]) <= 23 and int(zone[4:]) <= 59


def evaluate(case):
    operation = case["operation"]
    value = case["input"]["value"]
    kind = case["input"]["kind"]
    if operation.startswith("unicode."):
        if kind != "unicode_text" or unicodedata.unidata_version != "15.0.0":
            raise ValueError("Unicode 15.0.0 reference required")
        form = operation.split(".")[1].upper()
        return typed("unicode_text", unicodedata.normalize(form, value))
    if operation in ("number.int64_fits", "number.uint64_fits", "number.safe_integer"):
        if kind != "integer" or not re.fullmatch(r"-?(?:0|[1-9][0-9]*)", value):
            raise ValueError("canonical integer string required")
        bounds = {"number.int64_fits": (-(2**63), 2**63-1),
                  "number.uint64_fits": (0, 2**64-1),
                  "number.safe_integer": (-(2**53-1), 2**53-1)}
        lo, hi = bounds[operation]
        return typed("boolean", lo <= int(value) <= hi)
    if operation == "number.decimal_add":
        if kind != "decimal_pair" or not all(re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", v) for v in value):
            raise ValueError("finite fixed-point decimal strings required")
        with decimal.localcontext() as context:
            context.prec = 256
            context.traps[decimal.Inexact] = True
            context.traps[decimal.Rounded] = True
            answer = sum(map(decimal.Decimal, value), decimal.Decimal(0))
            result = format(answer, "f")
        if "." in result:
            result = result.rstrip("0").rstrip(".")
        return typed("decimal", "0" if answer == 0 else result)
    if operation == "date.gregorian" and kind == "date":
        return typed("boolean", valid_gregorian(value))
    if operation == "date.rfc3339_subset" and kind == "timestamp":
        return typed("boolean", valid_timestamp(value))
    if operation in ("json.valid", "json.unique_keys") and kind == "json_text":
        try:
            json_parse(value, unique=operation == "json.unique_keys")
            return typed("boolean", True)
        except (ValueError, RecursionError):
            return typed("boolean", False)
    if operation == "json.decode_string" and kind == "json_text":
        result = json_parse(value)
        if not isinstance(result, str):
            raise ValueError("expected JSON string")
        return typed("text", result)
    if operation == "csv.rows" and kind == "csv_text":
        result = list(csv.reader(io.StringIO(value, newline=""), strict=True))
        return typed("rows", result)
    if operation.startswith(("sql.","net.")):
        from .database_protocols import evaluate_database_protocols
        return evaluate_database_protocols(operation, kind, value)
    if operation.split(".")[0] in {"fs", "xml", "yaml", "media"}:
        from .files_formats import evaluate_files_formats
        return evaluate_files_formats(operation, kind, value)
    if operation.split(".")[0] in {"encoding", "name", "geo", "locale"}:
        from .international import evaluate_international
        return evaluate_international(operation, kind, value)
    raise ValueError(f"unsupported operation/input pair: {operation}/{kind}")
