# Catalog

Extract edgeatlas-catalog.zip from a release and open index.html. The catalog works offline without a server; all records are embedded. Search by IDs, bilingual titles, tags, operations, data and profiles. Filter by category, operation, scope and tag. Details show exact input, expected result, complete JSON and method references. A #EA-... URL opens a specific case.

```bash
python -m pip install -r requirements.txt
python scripts/build_catalog.py --archive dist/edgeatlas-catalog.zip
```

The Catalog Pages workflow is ready. A repository administrator selects Settings → Pages → Build and deployment → Source: GitHub Actions once. Run the workflow manually or on the next main push. If Pages is not configured, deployment is skipped; the offline archive still works.

[GitHub publishing settings](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).

v0.4.0: version and reference filters, category counts, SQL template and dialect display, filtered JSONL download. The interface remains offline.
