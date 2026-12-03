# Using selected cases in tests

From a repository checkout, with requirements installed:

```bash
python -m edgeatlas select --category DB --introduced-in 0.4.0 --output sql.jsonl
python -m edgeatlas run --operation sql.affinity
```

The run command evaluates the built-in reference, not an external application. To test your own implementation, return an exact typed value with kind and value.

```python
import pytest
from edgeatlas.adapters import select_cases, pytest_params, check_case
from my_project import evaluate_case

@pytest.mark.parametrize("case", pytest_params(select_cases(operation="sql.compare")))
def test_sql(case):
    check_case(case, evaluate_case)
```

Install pytest separately when using this adapter. In Node.js 24:

```javascript
import test from 'node:test';
import {readJsonl,selectCases,checkCase} from './integrations/node.mjs';
import {evaluateCase} from './my-project.mjs';

for (const c of selectCases(readJsonl('edgeatlas.jsonl'),{operation:'net.percent_decode'})) {
  test(c.id,()=>checkCase(c,evaluateCase));
}
```

The Node helper accepts synchronous or asynchronous callbacks. Both adapters compare the entire typed result and report the case ID on failure. They do not execute SQL from dataset values or make network requests; application integration is the caller's responsibility. The release includes the operation taxonomy, including SQL templates and dialects.
