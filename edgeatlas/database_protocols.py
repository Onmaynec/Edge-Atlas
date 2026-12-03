import ipaddress
import re
import sqlite3
import urllib.parse
from contextlib import closing

from .reference import typed

TOKEN = r"[!#$%&'*+\-.^_`|~0-9A-Za-z]+"
HEX = re.compile(r"[0-9A-Fa-f]{2}")
UNRESERVED = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~"
QUERIES = {
    "compare": "SELECT ?1 = ?2, ?1 IS ?2, ?1 < ?2",
    "nocase": "SELECT ?1 = ?2 COLLATE NOCASE, ?1 < ?2 COLLATE NOCASE",
    "logic": "SELECT ?1 AND ?2, ?1 OR ?2, NOT ?1",
    "cast_integer": "SELECT CAST(CAST(?1 AS INTEGER) AS TEXT)",
    "aggregate": "WITH t(v) AS (VALUES (?1), (?2), (?3)) SELECT count(*), count(v), sum(v), min(v), max(v) FROM t",
    "left_join": "WITH a(v) AS (VALUES (?1)), b(v) AS (VALUES (?2)) SELECT a.v,b.v FROM a LEFT JOIN b ON a.v=b.v",
    "in_list": "SELECT ?1 IN (?2,?3), ?1 NOT IN (?2,?3)",
}
CONSTRAINTS = {"unique":"CREATE TABLE t(v UNIQUE)", "not_null":"CREATE TABLE t(v NOT NULL)", "check":"CREATE TABLE t(v CHECK(v >= 0))"}


def sql_result(op, args):
    with closing(sqlite3.connect(":memory:", isolation_level=None)) as db:
        db.execute("PRAGMA foreign_keys=ON")
        try:
            if op in QUERIES:
                cursor = db.execute(QUERIES[op], args)
            elif op == "affinity":
                db.execute("CREATE TABLE t(v NUMERIC, s TEXT, b BLOB)")
                db.execute("INSERT INTO t VALUES (?1,?1,?1)", args)
                cursor=db.execute("SELECT typeof(v),CAST(v AS TEXT),typeof(s),CAST(s AS TEXT),typeof(b),CAST(b AS TEXT) FROM t")
            elif op in CONSTRAINTS:
                if len(args) != (2 if op == "unique" else 1):
                    raise ValueError("wrong argument count")
                db.execute(CONSTRAINTS[op])
                for value in args:
                    db.execute("INSERT INTO t VALUES (?)", (value,))
                cursor = db.execute("SELECT count(*) FROM t")
            elif op == "foreign_key":
                parent, child = args
                db.execute("CREATE TABLE p(id INTEGER PRIMARY KEY)")
                db.execute("CREATE TABLE c(v REFERENCES p(id))")
                db.execute("INSERT INTO p VALUES (?)", (parent,))
                db.execute("INSERT INTO c VALUES (?)", (child,))
                cursor = db.execute("SELECT count(*) FROM c")
            elif op == "transaction":
                first, second, action = args
                if action not in ("commit", "rollback"):
                    raise ValueError("unknown transaction action")
                db.execute("CREATE TABLE t(v)")
                db.execute("INSERT INTO t VALUES (?)", (first,))
                db.execute("BEGIN")
                db.execute("INSERT INTO t VALUES (?)", (second,))
                db.execute("COMMIT" if action=="commit" else "ROLLBACK")
                cursor = db.execute("SELECT count(*),sum(v) FROM t")
            else:
                raise ValueError("unknown SQL operation")
            return typed("sql_rows", [list(row) for row in cursor.fetchall()])
        except sqlite3.IntegrityError:
            return typed("error", "constraint")


def is_token(text):
    return re.fullmatch(TOKEN, text) is not None


def hostname(text):
    if text.endswith("."):
        text = text[:-1]
    return bool(1 <= len(text) <= 253 and all(re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", label) for label in text.split(".")))


def ipv4(text):
    return bool(re.fullmatch(r"(?:0|[1-9][0-9]{0,2})(?:\.(?:0|[1-9][0-9]{0,2})){3}",text) and all(int(part)<=255 for part in text.split(".")))


def percent_decode(text):
    raw = bytearray()
    index = 0
    while index < len(text):
        char = text[index]
        if char == "%":
            digits = text[index+1:index+3]
            if not HEX.fullmatch(digits):
                return typed("error","invalid_percent")
            raw.append(int(digits,16))
            index += 3
        elif ord(char)<128 and ord(char) in UNRESERVED:
            raw.append(ord(char))
            index += 1
        else:
            return typed("error","invalid_percent")
    return typed("bytes_hex",raw.hex())


def http_uri(text):
    if not text.isascii() or any(ord(c)<=32 or ord(c)==127 or c=="\\" for c in text):
        return False
    if not re.fullmatch(r"https?://[^/?#]+(?:[/?#].*)?", text):
        return False
    try:
        split=urllib.parse.urlsplit(text)
        if split.username is not None or split.password is not None or not split.hostname:
            return False
        authority=split.netloc
        if authority.startswith("["):
            m=re.fullmatch(r"\[([0-9A-Fa-f:]+)\](?::([0-9]+))?",authority)
            if not m or not isinstance(ipaddress.ip_address(m[1]),ipaddress.IPv6Address):
                return False
        else:
            m=re.fullmatch(r"([^:]+)(?::([0-9]+))?",authority)
            if not m or not hostname(m[1]):
                return False
            if re.fullmatch(r"[0-9.]+",m[1]) and not ipv4(m[1]):
                return False
        if m[2] is not None and (len(m[2])>5 or not 1<=int(m[2])<=65535):
            return False
        return bool(re.fullmatch(r"(?:[A-Za-z0-9._~!$&'()*+,;=:@/?#-]|%[0-9A-Fa-f]{2})*",split.path+("?" + split.query if split.query else "")+("#"+split.fragment if split.fragment else "")) and text.count("#")<=1)
    except ValueError:
        return False


def http_message(raw, request):
    bad=typed("error","invalid_message")
    if len(raw)>4096 or b"\r\n\r\n" not in raw:
        return bad
    head,body=raw.split(b"\r\n\r\n",1)
    lines=head.split(b"\r\n")
    try:
        start=lines[0].decode("ascii")
        if request:
            parts=start.split(" ")
            if len(parts)!=3 or not is_token(parts[0]) or parts[2]!="HTTP/1.1" or not re.fullmatch(r"/[A-Za-z0-9._~!$&'()*+,;=:@/?%\-]*",parts[1]) or re.search(r"%(?![0-9A-Fa-f]{2})",parts[1]):
                return bad
            status=None
        else:
            m=re.fullmatch(r"HTTP/1\.1 ([1-5][0-9]{2}) [\x20-\x7e]*",start)
            if not m:
                return bad
            status=int(m[1])
        fields={}
        for line in lines[1:]:
            name,sep,value=line.partition(b":")
            if not sep or not is_token(name.decode("ascii")) or any(b<32 and b!=9 or b==127 for b in value):
                return bad
            key=name.lower()
            if key in fields:
                return bad
            fields[key]=value.strip(b" \t")
        if request and (b"host" not in fields or not fields[b"host"]):
            return bad
        if b"transfer-encoding" in fields:
            return bad
        length=fields.get(b"content-length")
        if length is not None and not re.fullmatch(rb"[0-9]{1,10}",length):
            return bad
        if status is not None and (status<200 or status in (204,304)):
            if body or length is not None:
                return bad
        elif length is None:
            if body or not request:
                return bad
        elif int(length)!=len(body):
            return bad
        return typed("metadata",{"body_bytes":len(body),"fields":len(fields),"version":"1.1"})
    except (UnicodeError,ValueError):
        return bad


def chunked_body(raw):
    bad=typed("error","invalid_message")
    output=bytearray()
    while raw:
        size_text,separator,tail=raw.partition(b"\r\n")
        if not separator or not re.fullmatch(rb"[0-9A-Fa-f]{1,8}",size_text):
            return bad
        size=int(size_text,16)
        if size==0:
            return typed("bytes_hex",output.hex()) if tail==b"\r\n" else bad
        if size>4096 or len(output)+size>4096 or len(tail)<size+2 or tail[size:size+2]!=b"\r\n":
            return bad
        output.extend(tail[:size])
        raw=tail[size+2:]
    return bad


def evaluate_database_protocols(operation,kind,value):
    prefix,op=operation.split(".")
    if prefix=="sql" and kind=="sql_args":
        return sql_result(op,value)
    if prefix!="net":
        raise ValueError("unsupported operation")
    if op in ("method","field_name") and kind=="http_text":
        return typed("boolean",is_token(value))
    if op=="status" and kind=="http_text":
        return typed("boolean",bool(re.fullmatch(r"[1-5][0-9]{2}",value)))
    if op=="port" and kind=="text":
        return typed("boolean",bool(re.fullmatch(r"(?:0|[1-9][0-9]{0,4})",value) and int(value)<=65535))
    if op=="ipv4" and kind=="ip_text":
        return typed("boolean",ipv4(value))
    if op=="ipv6" and kind=="ip_text":
        try:
            if not re.fullmatch(r"[0-9A-Fa-f:]+",value):
                raise ValueError("hex groups only")
            return typed("text",ipaddress.IPv6Address(value).compressed)
        except ValueError:
            return typed("error","invalid_ip")
    if op=="percent_encode" and kind=="bytes_hex":
        return typed("text",urllib.parse.quote_from_bytes(bytes.fromhex(value),safe=""))
    if op=="percent_decode" and kind=="uri_text":
        return percent_decode(value)
    if op=="hostname" and kind=="text":
        return typed("boolean",hostname(value))
    if op=="media_type" and kind=="http_text":
        return typed("boolean",bool(re.fullmatch(TOKEN+"/"+TOKEN,value)))
    if op=="cookie_pair" and kind=="http_text":
        return typed("boolean",bool(re.fullmatch(TOKEN+r"=[\x21\x23-\x2b\x2d-\x3a\x3c-\x5b\x5d-\x7e]*",value)))
    if op=="http_uri" and kind=="uri_text":
        return typed("boolean",http_uri(value))
    if op=="chunked_body" and kind=="bytes_hex":
        return chunked_body(bytes.fromhex(value))
    if op in ("http1_request","http1_response") and kind=="bytes_hex":
        return http_message(bytes.fromhex(value),op=="http1_request")
    raise ValueError("unsupported network input kind")
