# Каталог

Скачайте архив edgeatlas-catalog.zip из релиза, распакуйте в отдельную папку, откройте index.html. Каталог работает без сервера и доступа к интернету: все записи включены. Поиск по ID, названиям RU/EN, тегам, операциям, байтам, профилям; фильтры по категории, операции, области и тегу. Карточка показывает точные вход и ожидание, полную запись JSON и ссылку на методику. URL с #EA-... открывает выбранную запись.

Локальная сборка:

```bash
python -m pip install -r requirements.txt
python scripts/build_catalog.py --archive dist/edgeatlas-catalog.zip
```

GitHub Pages: workflow Catalog Pages готов. Владелец репозитория один раз выбирает Settings → Pages → Build and deployment → Source: GitHub Actions. Затем можно запустить workflow вручную или дождаться следующего push в main. При отсутствии настройки публикация пропускается; локальный архив не зависит от Pages.

[Документация GitHub](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).

v0.4.0: фильтры версии и источника, статистика категорий, отображение SQL-шаблона и диалекта, скачивание отфильтрованных записей JSONL. Интерфейс остаётся автономным.
