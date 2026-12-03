# SDK и интеграция с тестами (0.7.0)

Скачайте из релиза одной версии `manifest.json`, `edgeatlas.jsonl` и нужный SDK. Данные CC0, код SDK MIT. Пакеты не опубликованы в PyPI/npm registry; устанавливаются из файлов GitHub Releases.

## Python

Рекомендуем Python 3.12 (минимум 3.10).

```bash
python -m pip install edgeatlas_sdk-0.7.0-py3-none-any.whl
```

```python
from edgeatlas_sdk import Dataset, check_case

data = Dataset.open("download")
print(data.version, data.count)

for case in data.iter_cases(operation="encoding.base64_decode", version="0.6.0"):
    print(case["id"], case["input"])
```

Проверка собственной реализации с pytest (устанавливается отдельно):

```python
import pytest
from edgeatlas_sdk import Dataset, pytest_params, check_case
from my_project import evaluate_case

data = Dataset.open("download")

@pytest.mark.parametrize("case", pytest_params(data.select(operation="encoding.base64_decode")))
def test_decoder(case):
    check_case(case, evaluate_case)
```

## JavaScript

Рекомендуем Node.js 24 (минимум 20; ESM). TypeScript-декларации входят в пакет.

```bash
npm install ./edgeatlas-sdk-0.7.0.tgz
```

```javascript
import test from 'node:test';
import {Dataset,checkCase} from 'edgeatlas-sdk';
import {evaluateCase} from './my-project.mjs';

const data = await Dataset.open('download');
for await (const c of data.iterCases({operation:'encoding.base64_decode',version:'0.6.0'})) {
  test(c.id,()=>checkCase(c,evaluateCase));
}
```

## Контракт SDK

- `Dataset.open` читает локальный manifest.json и сверяет длину и SHA-256 файла edgeatlas.jsonl. Проверяется версия манифеста; источник самого manifest должен быть доверенным (сверьте SHA256SUMS из релиза). После открытия не изменяйте выгрузку.
- `iter_cases` / `iterCases` потоково читают JSONL; при полном обходе проверяют число записей, ID, отсутствие дублей и поддерживаемую версию схемы. `select` возвращает отсортированный по ID массив/список.
- Параметры фильтра: category, operation, version (introduced_in), scope, profile, reference, tag и case_id (Python) / caseId (JS); одновременно действуют все заданные фильтры.
- `iter_jsonl` / `iterJsonl`, `read_jsonl` / `readJsonl`, `select_cases` / `selectCases` работают с локальными данными без manifest; проверка хеша в этом случае лежит на вызывающем коде.
- `check_case` / `checkCase` сравнивают типизированный объект kind/value целиком. JS поддерживает асинхронный evaluator; Python — синхронный. Пользователь сам задаёт реализацию. SQL или URI из корпуса не исполняются автоматически.
- Поддерживаются контрактные схемы 0.1.0–0.7.0. SDK проверяет базовую структуру, не полную JSON Schema и не семантику каждой операции; эталонная валидация остаётся в проекте. Сетевых запросов нет. CI проверяет Python 3.12 и Node 24 на трёх ОС.

Из клона по-прежнему доступны:

```bash
python -m edgeatlas select --category DB --introduced-in 0.4.0 --output sql.jsonl
python -m edgeatlas select --operation encoding.base64_decode --tag base64-pair
python -m edgeatlas run --operation sql.affinity
```

Также работают прежние адаптеры `edgeatlas.adapters` и `integrations/node.mjs`.

SDK 0.7 читает выпуски 0.1–0.7 и сохраняет интерфейс 0.6. Для полного корпуса 0.7 требуется SDK 0.7: прежние пакеты намеренно отклоняют незнакомые версии схем. Пример выборки Base64 по версии 0.6 остаётся актуальным.
