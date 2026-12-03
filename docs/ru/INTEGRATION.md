# Интеграция с тестами

Из клона репозитория после установки requirements:

```bash
python -m edgeatlas select --category DB --introduced-in 0.4.0 --output sql.jsonl
python -m edgeatlas run --operation sql.affinity
```

run запускает встроенный эталон, а не внешнее приложение. Для тестирования собственной реализации передайте функцию, возвращающую точное типизированное значение kind/value.

```python
import pytest
from edgeatlas.adapters import select_cases, pytest_params, check_case
from my_project import evaluate_case

@pytest.mark.parametrize("case", pytest_params(select_cases(operation="sql.compare")))
def test_sql(case):
    check_case(case, evaluate_case)
```

Для адаптера pytest установите pytest отдельно. Node.js 24:

```javascript
import test from 'node:test';
import {readJsonl,selectCases,checkCase} from './integrations/node.mjs';
import {evaluateCase} from './my-project.mjs';

for (const c of selectCases(readJsonl('edgeatlas.jsonl'),{operation:'net.percent_decode'})) {
  test(c.id,()=>checkCase(c,evaluateCase));
}
```

Адаптер Node.js поддерживает синхронные и асинхронные функции. Оба сверяют полное типизированное значение, указывают ID при ошибке. Они не исполняют SQL из входных данных и не отправляют запросы в сеть. Реализацию адаптируемого приложения задаёт пользователь. Таксономия с SQL-шаблонами и диалектами входит в релиз.
