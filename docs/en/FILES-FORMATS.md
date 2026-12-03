# Files & formats profiles (0.3.0)

The 2,802 additions are original synthetic fixtures. A rejected input is outside the named profile, not necessarily invalid in every implementation.

| Operation | Contract |
|---|---|
| encoding.utf32le/be_encode/decode | Explicit endianness; Unicode scalar values only; BOM treated as an ordinary U+FEFF; malformed/incomplete units rejected. |
| fs.posix_component | Nonempty UTF-8 name, at most 255 bytes, no slash, NUL, surrogates, dot or dot-dot. |
| fs.windows_component | Conservative filename policy: at most 255 UTF-16 code units, no controls, reserved characters or device names (including COM/LPT superscript digits), leading space or trailing space/dot. |
| fs.portable_component | Windows policy plus ASCII letters, digits, dot, underscore and hyphen; no leading hyphen. |
| fs.*_relative | Components separated by slash for POSIX/portable or backslash for Windows, no empty/dot/dot-dot components, UTF-8 length at most 1024 bytes. |
| xml.safe_root | ElementTree expanded root name, including namespace URI in braces; DTD, entities and external references forbidden. |
| xml.safe_text | Concatenated descendant text in document order; same parser restrictions. |
| yaml.safe_scalar | One document, string-only scalar, no implicit numeric/boolean/null conversion. |
| yaml.safe_sequence | Flat sequence of strings. |
| yaml.safe_mapping | Flat scalar-to-scalar pairs, sorted by Unicode code point; duplicate and merge keys rejected. |
| media.png_ihdr | Exactly 33 bytes: signature and IHDR, length, CRC, dimensions, bit depth/color compatibility, method and interlace. |
| media.gif_screen | Exactly 13 bytes: signature and logical screen descriptor, dimensions and background index within a declared global table. |
| media.wave_pcm | Complete minimal RIFF/WAVE PCM with fixed 16-byte fmt chunk, data chunk, mono/stereo, 8/16 bits, rate 1–192000, size/alignment/byte rate and zero padding. |

Filesystem profiles are lexical policies, not filesystem probes: actual limits, case sensitivity, normalization, mounts, symlinks, permissions and containment are outside their scope. XML uses defusedxml over ElementTree/Expat, with no DTD or external resolution; not full XML conformance. YAML uses PyYAML BaseLoader with no tags, anchors, aliases or directives, maximum collection depth 4 and 512 parser events; it is not a full YAML 1.2 schema implementation. Limits apply to these fixtures and do not replace application input size limits or security review. PNG/GIF prefixes are not complete images; no decoding or playback is claimed. The WAVE subset excludes extra chunks and compressed formats.

New hexadecimal byte values include exact decoded length and SHA-256. Older records and their schema versions do not change. Source references are descriptive; no upstream corpus is redistributed.

References: [Microsoft naming](https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file), [XML 1.0](https://www.w3.org/TR/REC-xml/), [YAML 1.2.2](https://yaml.org/spec/1.2.2/), [PNG](https://www.w3.org/TR/png-3/), [GIF89a](https://www.w3.org/Graphics/GIF/spec-gif89a.txt), [WAVEFORMATEX](https://learn.microsoft.com/en-us/windows/win32/api/mmreg/ns-mmreg-waveformatex).
