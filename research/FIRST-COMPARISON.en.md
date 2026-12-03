# First comparison: Python and JavaScript

**Corpus:** EdgeAtlas 0.1.0. **Environment:** Linux x86_64, CPython 3.12.16 (Unicode 15.0.0), Node.js 24.22.3 (Unicode 17.0, ICU 78.3).

## Question

Do normalization, JSON syntax and safe integer operations match explicit expectations? How does ordinary JavaScript Number addition differ from exact decimal addition?

| Measurement | Tested | Matched |
|---|---:|---:|
| CPython reference, entire corpus | 317 | 317 |
| Node.js, supported operations | 160 | 160 |
| Unicode normalization | 88 | 88 |
| JSON syntax and string decoding | 58 | 58 |
| Safe integer range | 14 | 14 |

157 cases were not compared as equivalent Node operations. A separate descriptive comparison of 30 decimal pairs found 16 whose binary64 Number result rendered to a different decimal value from the exact sum. For example, 0.1 + 0.2 renders as 0.30000000000000004. This is not a JavaScript conformance failure: binary64 and exact decimal are different arithmetic operations. Comparing rendered decimal values does not measure the exact binary error of each result.

```bash
python -m pip install -r requirements.txt
python research/run_comparison.py --output dist/comparison.json
```

[Raw observations](results/first-comparison.json) contain all comparisons and decimal pairs. This is a deliberately selected fixture corpus, not a random sample of production inputs or complete conformance test. The result is not a population-wide failure rate. The runtimes use different Unicode versions, so equivalence applies only to the selected inputs.
