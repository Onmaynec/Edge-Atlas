# Research Edition: границы и контрасты

Воспроизведение из клона: CPython 3.12, Node.js 24.

```bash
python -m pip install -r requirements.txt
npm ci --prefix research --ignore-scripts --no-audit --no-fund
python scripts/generate_research.py
python research/run_comparison.py --output dist/comparison.json --coverage-output dist/coverage.json --require-match
```

[Сводка локального эксперимента](results/research-edition-summary.json) фиксирует фактические версии и числа. Релиз содержит полные per-ID результаты и контрольные суммы.

| Выборка | Проверено | Совпало |
|---|---:|---:|
| Python против явных ожиданий | 12 791 | 12 791 |
| Node.js, включая SQLite | 8 658 | 8 658 |
| Общая SQL-подгруппа PostgreSQL/PGlite | 1 114 | 1 114 |

Вторая и третья выборки пересекаются: 8 658 уникальных записей сравнивались хотя бы с одним peer, 4 133 проверены эталонной реализацией без такого сравнения. Это не оценка полноты стандартов. SQLite в Python и Node — разные привязки и версии одного движка, не независимые СУБД. PGlite — встроенный PostgreSQL WASM, не сетевой сервер.

## Контрастные тесты

- Unicode: алгоритм Hangul из UAX #15; проверяются начальные Jamo, граничные и центральная гласные, отсутствие и крайние конечные Jamo. Матрица NFC/NFD/NFKC/NFKD не является официальным тестовым набором Unicode. CPython использует Unicode 15.0.0, Node в локальном запуске — 17.0; версии фиксируются в отчёте.
- JSON: экранированные символы, границы ASCII, одинаковые имена в одном объекте и в разных объектах. Из 373 векторов профиля уникальности 232 отличаются от поведения обычного JSON.parse и стандартного Python-декодера.
- URI: один и тот же символ в path, query и fragment в сыром и percent-encoded виде. Из 847 URI у WHATWG URL 154 отличия от строгого профиля, у Python urlsplit с проверкой hostname — 158. Никаких сетевых запросов.
- SQL: сравнение разных классов хранения SQLite, NULL/IS и IN/NOT IN. PostgreSQL сравнивается на явно типизированном общем подмножестве целых и NULL. Наблюдения CAST остаются отдельными.

## Индекс покрытия

coverage.json группирует данные по operation, profile, scope и reference. Для каждого peer: match, mismatch, observed или not_applicable. reference_only_ids — ID без явного сравнения, включая случаи с наблюдениями. mismatch_ids — только реальные несовпадения с контрактом. Объект environment даёт версии реализаций. Список node_results и postgresql_results в comparison.json хранит точные ID, ожидаемое и фактическое значения. Наблюдения не превращаются в нормативные ошибки; --require-match завершает команду ненулевым кодом только при несовпадениях сравнений. Ошибки выполнения и повреждённые отчёты также не скрываются.

Корпус синтетический, без переиздания сторонних тестов; все записи v0.4.0 защищены контрольным хешем.
