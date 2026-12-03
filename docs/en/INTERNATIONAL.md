# International data 0.2.0

| Operations | Contract |
|---|---|
| encoding.utf8_encode/decode | RFC 3629 exact UTF-8 bytes; reject overlong forms, invalid continuations, surrogate code points and values above U+10FFFF. Preserve U+FEFF. |
| encoding.utf16le/be_encode/decode | Explicit byte order; no automatically inserted or removed BOM. Reject odd byte lengths and unmatched surrogates. |
| encoding.base64_encode/decode | RFC 4648 standard alphabet, padded output. Strict decoding requires canonical padding and zero pad bits. |
| name.display_allowed | Nonempty after whitespace testing; exclude Cc, Cs, Zl and Zp. Other characters, including punctuation, spaces and joiners, are allowed. Not identity validation. |
| name.display_nfc | NFC without trimming, case changes, name reordering or transliteration. |
| geo.coordinates | Optional sign, ASCII decimal strings, no exponent or grouping; latitude ±90, longitude ±180 inclusive, compared without rounding. |
| geo.postal_us | Syntax 99999 or 99999-9999. |
| geo.postal_ca | Demonstration syntax A9A 9A9 with ASCII A–Z; not all postal-service restrictions. |
| geo.postal_jp | Syntax 999-9999. |
| locale.decimal_dot/comma | Strict ASCII digits, optional sign and fractional part, operation-specific separator, no grouping. Canonical decimal result. |
| locale.minor_units_0/2/3 | Integer minor units as exact fixed-scale decimal strings. Scales are explicit, not currency-code lookup. |

`bytes_hex` consists of lowercase hexadecimal byte pairs, including empty input. `base64_text` preserves exact, possibly invalid input. `error` is either `invalid_encoding` or `invalid_format`; exception messages are not part of the contract.

Names and postal values are synthetic fixtures, not real identities or delivery guarantees. Coordinates test numerical bounds, not geocoding. Localization profiles are intentionally limited; this is not CLDR or ISO 4217 coverage.

## Provenance

All 1,977 records are original. Schema 0.2.0 distinguishes authored-fixture, derived-fixture and licensed-import. A future imported case requires an approved dataset registry entry, record locator, snapshot SHA-256, URL, version and matching SPDX license CC0-1.0. The registry is empty: no external dataset is approved or redistributed. Other licenses require separate corpus packaging and a contract update. Normative references describe the method; they are not redistributed source datasets.
