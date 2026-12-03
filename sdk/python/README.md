# EdgeAtlas SDK — Python

Локальный SDK для загрузки проверенных JSONL-корпусов EdgeAtlas, выборки и проверки типизированных результатов собственной реализации. Не содержит сам корпус и не выполняет сетевые запросы. Поддерживает схемы 0.1.0–0.6.0. Скачайте wheel, manifest.json и edgeatlas.jsonl из релиза; установите wheel через pip.

```python
from edgeatlas_sdk import Dataset, check_case

dataset = Dataset.open("download")
for case in dataset.iter_cases(operation="encoding.base64_decode"):
    # check_case(case, my_evaluator)
    print(case["id"])
```

[Документация](https://github.com/Onmaynec/Edge-Atlas/blob/main/docs/ru/INTEGRATION.md).
