# Database & protocols profiles (0.4.0)

All 4,733 additions are original synthetic fixtures. SQL cases identify a SQLite 3 profile; not a claim about every SQL dialect. Scripts use fixed statement templates, bound parameters and a new in-memory database for each case. No corpus value is executed as SQL. `sql_args` arrays are ordered parameters; `sql_rows` are ordered rows of NULL, strings and safe integers. A stable `constraint` error does not promise a particular engine error message. The [operation taxonomy](../../taxonomy/operations.json) contains the SQL scenarios (multi-step descriptions are not single executable scripts).

| SQL operation | Contract |
|---|---|
| compare | =, IS, < with bound values, no column affinity. |
| nocase | ASCII SQLite NOCASE equality and ordering. |
| logic | AND, OR, NOT with integer or NULL truth values. |
| cast_integer | SQLite CAST to INTEGER, then exact decimal text. |
| aggregate | count(*), count(v), sum, min, max of three integers/NULL. |
| unique, not_null, check | Fixed UNIQUE, NOT NULL and CHECK(v >= 0) schemas, success count or constraint. |
| foreign_key | One parent and child with foreign keys enabled. |
| transaction | First insert autocommitted; second committed or rolled back; count and sum. |
| left_join, in_list | Fixed single-row LEFT JOIN, IN and NOT IN against two values. |
| affinity | NUMERIC, TEXT and BLOB affinity of the same bound value; typeof and text representation. |

| Network operation | Contract |
|---|---|
| method, field_name | RFC 9110 token syntax, not registry membership. |
| status | ASCII decimal 100–599, not status assignment. |
| port | Canonical decimal 0–65535 (port zero is not a connection claim). |
| ipv4 | Four decimal octets without leading zeroes. |
| ipv6 | Hexadecimal groups, canonical RFC 5952-style compression; no zone IDs or dotted tail. |
| percent_encode/decode | Isolated byte component; unreserved ASCII or %HH. No form-style plus conversion, no repeated decoding. |
| hostname | ASCII DNS-like labels, optional trailing dot; no IDNA conversion or DNS lookup. |
| media_type | Two tokens separated by slash, no parameters or registration requirement. |
| cookie_pair | One unquoted name=value pair, no attributes. |
| http_uri | Lowercase HTTP(S), ASCII hostname/strict IPv4 or bracketed hex IPv6; optional port 1–65535; no userinfo, raw controls, backslash or malformed escapes. Not a WHATWG URL validator. |
| http1_request/response | Exactly one complete HTTP/1.1 message, origin-form request target, nonempty Host for requests; no duplicate fields, obs-fold or Transfer-Encoding. Content-Length when needed, matched to actual bytes; no connection-close framing, no HEAD/CONNECT semantics. No-body status 1xx/204/304 rejects length in this conservative profile. Host value itself is not fully validated. |
| chunked_body | Isolated chunked body, no extensions or trailers, CRLF framing, one terminal zero chunk, at most 4096 decoded bytes. Not a combined HTTP-message parser. |

No connections, DNS requests, or access to remote hosts are made. These are bounded research fixtures and policies, not production security validators. Content-Length and chunked profiles are deliberately separate. Never infer interoperability of an unsupported protocol variant from a passing fixture.

Other additions exercise a 400-year Gregorian leap cycle, integer boundary offsets and duplicate JSON keys after escape decoding. New byte values retain length and SHA-256.

References: [SQLite typing](https://www.sqlite.org/datatype3.html), [expressions](https://www.sqlite.org/lang_expr.html), [foreign keys](https://www.sqlite.org/foreignkeys.html), [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html), [RFC 9112](https://www.rfc-editor.org/rfc/rfc9112.html), [RFC 3986](https://www.rfc-editor.org/rfc/rfc3986.html), [RFC 5952](https://www.rfc-editor.org/rfc/rfc5952.html), [RFC 6265](https://www.rfc-editor.org/rfc/rfc6265.html).
