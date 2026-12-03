# SDK and test integration (0.7.0)

Download manifest.json, edgeatlas.jsonl and the corresponding SDK from the same GitHub release. The data is CC0 and the SDK code is MIT. Packages are release assets, not published to PyPI or the npm registry.

## Python (3.10+, 3.12 recommended)

```bash
python -m pip install edgeatlas_sdk-0.7.0-py3-none-any.whl
```

```python
import pytest
from edgeatlas_sdk import Dataset, pytest_params, check_case
from my_project import evaluate_case

data = Dataset.open("download")
@pytest.mark.parametrize("case", pytest_params(data.select(operation="encoding.base64_decode")))
def test_decoder(case):
    check_case(case, evaluate_case)
```

pytest is optional and installed separately. iter_cases streams records in file order.

## JavaScript (Node 20+, Node 24 recommended)

```bash
npm install ./edgeatlas-sdk-0.7.0.tgz
```

```javascript
import test from 'node:test';
import {Dataset,checkCase} from 'edgeatlas-sdk';
import {evaluateCase} from './my-project.mjs';

const data=await Dataset.open('download');
for await(const c of data.iterCases({operation:'encoding.base64_decode',version:'0.6.0'})){
  test(c.id,()=>checkCase(c,evaluateCase));
}
```

TypeScript declarations included. Dataset.open checks the JSONL size and SHA-256 against a trusted local manifest; verify manifest authenticity using the release checksums and do not modify the files after opening. Full iteration checks record count and duplicate IDs, record generation and basic typed-contract shape. select returns results sorted by ID. Filters combine category, operation, version (introduced_in), scope, profile, reference, tag and case_id (Python) / caseId (JS). read_jsonl/readJsonl and iter_jsonl/iterJsonl work without a manifest; integrity is the caller's responsibility. check_case/checkCase compares the complete typed kind/value; JS supports async evaluators. The SDK supports schemas 0.1.0–0.7.0, not full JSON Schema validation or reference execution. No networking or automatic SQL execution. Reference tooling and existing adapters remain available in the checkout. CI tests Python 3.12 and Node 24 across three operating systems.

SDK 0.7 reads releases 0.1–0.7 and retains the 0.6 interface. Opening the full 0.7 corpus requires SDK 0.7 because older packages deliberately reject unknown schema versions. The 0.6 Base64 selection example remains applicable.
