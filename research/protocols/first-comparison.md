# Protocol EA-R-0001

- Corpus: version 0.1.0, all active cases.
- Reference: CPython 3.12, Unicode 15.0.0.
- Comparison: Node.js native String.normalize, JSON.parse, Number.isSafeInteger.
- Operation eligibility: unicode.*, json.valid, json.decode_string, number.safe_integer.
- Pass iff decoded expected and actual primitive results match exactly.
- Separate observation: render Number(a)+Number(b) and compare the rendered decimal value to exact decimal sum; not a conformance claim.
- Run locally with research/run_comparison.py. Node subprocess timeout: 30 seconds; no input is evaluated as executable code.
- Record runtime, Unicode/ICU versions, OS, machine architecture, individual case ID and value. No performance conclusions.
