<div align="center">
  <img src="assets/logo.svg" width="92" alt="EdgeAtlas">

  <h1>EdgeAtlas</h1>
  <p>Открытые пограничные тестовые случаи для надёжной обработки данных.</p>

  [English](README.en.md) · [Релизы](https://github.com/Onmaynec/Edge-Atlas/releases) · [Документация](docs/ru/) · [Исследование](research/RESEARCH-EDITION.ru.md)
</div>

EdgeAtlas — набор небольших, проверяемых примеров, которые выявляют ошибки на границах данных: необычные символы, потерю числовой точности, неправильные даты, неоднозначности JSON и CSV. Каждый случай содержит точные входные данные, операцию, эталон, профиль применимости и происхождение.

## Корпус v0.7.0

| Раздел | Случаев |
|---|---:|
| Unicode | 1 983 |
| Числа | 2 542 |
| Даты и время | 2 398 |
| JSON, CSV, XML и YAML | 2 208 |
| Файлы и пути | 2 292 |
| Мультимедиа | 1 447 |
| Кодировки | 7 120 |
| Имена | 1 114 |
| Адреса и география | 827 |
| Локализация | 1 608 |
| Базы данных и SQL | 3 147 |
| HTTP и сети | 3 382 |
| **Всего** | 30 068 |

79 проверяемых операций, все 12 категорий. Все 21 435 прежних записей сохранены без изменения; добавлены 8 633 вектора в девяти категориях. Независимая матрица расширена на даты, целые числа, отображаемые имена, географические профили и локализацию. SDK Python и JavaScript 0.7 сохраняют прежний API и читают старые выпуски. Покрытие и результаты сравнения публикуются отдельно; это не исчерпывающий тест стандартов.

[SQL и протоколы](docs/ru/DATABASE-PROTOCOLS.md) · [Новый эксперимент](research/RESEARCH-EDITION.ru.md) · [Каталог (локально и GitHub Pages)](docs/ru/CATALOG.md)

## Использование

Готовые файлы распространяются в [GitHub Releases](https://github.com/Onmaynec/Edge-Atlas/releases): JSON, JSONL, CSV, SQLite и Parquet. Сверяйте SHA-256 по манифесту конкретного выпуска. Канонические исходники доступны в [data/](data/).

Например, после скачивания edgeatlas.jsonl:

```python
import json

with open("edgeatlas.jsonl", encoding="utf-8") as file:
    cases = [json.loads(line) for line in file]

for case in cases:
    if case["operation"] == "unicode.nfc":
        print(case["id"], repr(case["input"]["value"]),
              repr(case["expectations"][0]["value"]["value"]))
```

SQL-поиск в edgeatlas.sqlite:

```sql
SELECT c.id, t.title, e.profile, e.value_json
FROM cases AS c
JOIN case_texts AS t ON t.case_id = c.id
JOIN expectations AS e ON e.case_id = c.id
WHERE c.category_id = 'UNI' AND t.locale = 'ru'
ORDER BY c.id;
```

## Выборка и запуск

```bash
python -m edgeatlas select --category DB --output sql-cases.jsonl
python -m edgeatlas run --operation net.chunked_body
```

[Установка SDK Python/JavaScript и интеграция с pytest/node:test](docs/ru/INTEGRATION.md). SQL-шаблоны и диалект находятся в taxonomy/operations.json, также поставляемом с релизом.

## Сборка из исходников

Нужны CPython 3.12 и для сравнительного эксперимента Node.js 24.

```bash
python -m pip install -r requirements.txt
python scripts/generate_seed.py
python scripts/generate_international.py
python scripts/generate_files_formats.py
python scripts/generate_database_protocols.py
python scripts/generate_research.py
python scripts/generate_integration.py
python scripts/generate_coverage.py
python -m edgeatlas validate
python -m edgeatlas build --output dist
python -m edgeatlas verify --output dist
python -m pip install setuptools==84.2.1 wheel==0.48.0
python scripts/check_sdk.py --output dist
python scripts/build_catalog.py --archive dist/edgeatlas-catalog.zip
python -m unittest discover -s tests -v
npm ci --prefix research --ignore-scripts --no-audit --no-fund
node --test integrations/node.test.mjs
python research/run_comparison.py --output dist/comparison.json --coverage-output dist/coverage.json --require-match
```

Эталон и сборка запускаются из клона; отдельно устанавливаемый SDK работает с выгрузкой и не требует исходного репозитория.

## Принципы

- Постоянный ID и версия записи, исходный ввод не нормализуется.
- Нормативные ожидания отделены от выбранных политик и наблюдений.
- Для целых и десятичных чисел используются строки с явным типом.
- Проверка схемы, семантики, уникальности, источников и эквивалентности форматов.
- Эксперименты публикуются с фактическими результатами и версиями инструментов.

[Формат данных](docs/ru/DATA.md) · [Профили](docs/ru/PROFILES.md) · [Методология](docs/ru/QUALITY.md) · [План развития](ROADMAP.md) · [Участие](CONTRIBUTING.md)

## Лицензия

Оригинальный корпус — [CC0 1.0](LICENSES/CC0-1.0.txt), код и документация — [MIT](LICENSE). В v0.7.0 сторонние корпуса пока не переиздавались. Ссылки на стандарты не означают их лицензирование EdgeAtlas.
