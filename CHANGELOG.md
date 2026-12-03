# Журнал изменений / Changelog

## 0.7.0 — Coverage Expansion

- 30 068 записей, 8 633 новых проверенных случая в девяти категориях; все 21 435 ранее выпущенных записей сохранены.
- Границы календаря, синтетических отображаемых имён, почтовых профилей, файловых путей, локализации, медиа, Unicode, JSON/XML и IPv4.
- 14 дополнительных операций Node-peer: календарь, точные целые, география, локализация и имена; 24 984 явных сравнения Node.js и 1 114 PGlite, без расхождений в локальном эксперименте.
- coverage.json 1.1.0: статистика по категориям и поколению записей.
- SDK 0.7 сохраняют API 0.6 и поддерживают все семь схем; старые SDK требуют обновления для нового корпуса.

English: 30,068 cases (+8,633), unchanged prior records, 14 additional peer operations, expanded coverage breakdown and backward-compatible SDK APIs.

## 0.6.0 — Developer Integration

- 21 435 записей, 8 644 новых вектора; все 12 791 прежних неизменны.
- Независимые SDK Python (wheel) и JavaScript (npm tarball) без сторонних runtime-зависимостей; проверка SHA-256 JSONL, потоковое чтение, выборки по профилям, источникам, тегам, операциям и версиям.
- Установка обоих пакетов вне клона и проверка совпадения ID; регрессии повреждённого файла, дублей, неподдерживаемой схемы и количества записей.
- Новые тесты Base64, UTF, целых, CSV, минорных единиц и координат; шесть поколений схем.
- Расширенные CLI-фильтры и проверка неизменности всего v0.5.0; SDK-артефакты входят в контрольные суммы релиза.

English:
- 21,435 cases; 8,644 additions and all 12,791 prior cases unchanged.
- Dependency-free Python wheel and JavaScript npm tarball; verified local JSONL, streaming and profile/reference/tag filters.
- Isolated package installation, matching IDs, corruption and compatibility checks, expanded boundary corpus and six preserved schemas.

## 0.5.0 — Research Edition

- 12 791 запись, 3 279 новых контрастных векторов, все 9 512 прежних записей сохранены.
- Unicode Hangul: композиция/декомпозиция; JSON: escape, вложенные и повторные ключи; URI: позиции символов и percent-escape; SQL: сравнение типов и трёхзначная логика.
- Версионированный индекс coverage.json: точные ID, профили, нормативные ожидания и политики, сравнения и наблюдения.
- 8 658 сравнений Node.js и 1 114 PostgreSQL/PGlite без несовпадений в локальном эксперименте.
- Пять поколений схем, отдельная проверка SHA-256 корпуса v0.4.0.

English:

- 12,791 records, 3,279 new contrast vectors; all 9,512 prior records unchanged.
- Hangul normalization, JSON escape and duplicate-key contrast, URI character-position contrast, SQL storage classes and three-valued logic.
- Versioned coverage.json with per-profile outcomes and exact reference-only IDs; parser observations distinct from comparisons.
- 8,658 Node.js and 1,114 PostgreSQL/PGlite comparisons with no mismatches in the local experiment.

## 0.4.0 — Database & Protocols

- 9 512 записей, 79 операций, 12 категорий; 4 733 новых случая, все 4 779 прежних сохранены.
- 2 077 SQL-векторов SQLite: NULL, affinity, сравнения, агрегаты, ограничения, JOIN, транзакции.
- 1 942 сетевых вектора: HTTP/1.1, chunked, IP, URI, cookie, MIME, percent-encoding.
- 714 дополнительных примеров чисел, дат и повторных JSON-ключей.
- Четыре версии схем; типизированные SQL-параметры и строки результатов.
- Отдельные сравнения Node.js и PGlite; воспроизводимые наблюдения URL, HTTP и CAST.
- Адаптеры Python/pytest и JavaScript, команды select/run, JSONL-выгрузка и фильтры каталога.

English:

- 9,512 records, 79 operations, all 12 categories; 4,733 additions; all 4,779 earlier records unchanged.
- 2,077 SQLite and 1,942 HTTP/network vectors; 714 date, numeric and JSON additions.
- Typed SQL parameters/results, four retained schemas, Node/PGlite comparisons.
- Python/pytest and JavaScript adapters, select/run commands and filtered offline catalog export.

## 0.3.0 — Files & Formats

- 4 779 записей, 51 операция, 10 категорий; 2 802 новых случая, все 1 977 прежних сохранены.
- UTF-32 LE/BE, POSIX/Windows/portable, XML/YAML, PNG/GIF и WAVE PCM.
- Длина и SHA-256 новых байтовых значений, сохранение трёх схем, более строгий реестр происхождения.
- Независимые сравнения UTF-32 и медиапрофилей в Node.js, наблюдения о XML, обновлённый автономный каталог.

English:

- 4,779 cases, 51 operations, 10 categories; 2,802 additions, all 1,977 earlier records unchanged.
- UTF-32 LE/BE, POSIX/Windows/portable, XML/YAML, PNG/GIF and WAVE PCM.
- Length and SHA-256 for new byte values, three retained schemas, stricter provenance registry.
- Separate Node.js comparisons for UTF-32 and media profiles, XML observations and updated offline catalog.

## 0.2.0 — International Data

### Русский

- 1 977 проверенных записей, 33 операции, 8 категорий. Все 317 записей v0.1.0 сохранены без изменения.
- 1 437 проверок кодировок: UTF-8, UTF-16LE/BE, Base64, границы скалярных значений и повреждённые последовательности.
- 63 случая с отображаемыми именами, 71 географический профиль, 89 проверок локализации.
- Два совместимых поколения схемы записей; модель происхождения для одобренных CC0-источников.
- Пять форматов данных, статический RU/EN-каталог и полный отчёт сопоставления Python / Node.js.
- Для локального каталога распакуйте `edgeatlas-catalog.zip` и откройте `index.html`. Проверяйте файлы по `SHA256SUMS` и `EXTRAS-SHA256SUMS`.

### English

- 1,977 verified cases, 33 operations, 8 categories; all 317 v0.1.0 records remain unchanged.
- 1,437 encoding checks: UTF-8, UTF-16LE/BE, Base64, scalar boundaries and malformed sequences.
- 63 display-name cases, 71 geography checks and 89 localization cases.
- Two supported record schema generations; provenance model for approved CC0 sources.
- Five data formats, bilingual offline catalog and full Python/Node.js comparison results.
- Extract `edgeatlas-catalog.zip` and open `index.html`; verify files using both checksum lists.

Postal and name policies are transport/syntax examples, not real-world address or identity validation. No upstream datasets are redistributed.


## 0.1.0 — Foundation

- 317 оригинальных тестов: Unicode (88), числа (68), даты (74), JSON/CSV (87).
- 14 операций, версия схемы 0.1.0 и реестр источников.
- Валидатор, воспроизводимый seed, пять форматов, манифест и SHA-256.
- Первый эксперимент CPython/Node.js; 160 сравнений и 30 наблюдений арифметики binary64.
- Документация RU/EN, регрессионные проверки, лицензии MIT / CC0.

---

- 317 original cases: Unicode (88), numbers (68), dates (74), JSON/CSV (87).
- 14 operations, schema version 0.1.0, reference registry.
- Validator, reproducible seed, five exports, manifest and checksums.
- First CPython/Node.js comparison: 160 contract comparisons and 30 binary64 arithmetic observations.
- Bilingual documentation, regression tests, MIT / CC0.
