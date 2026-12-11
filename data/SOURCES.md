# Dataset sources

| Item | Value |
|------|-------|
| Name | FastAPI documentation (English) |
| URL | https://github.com/fastapi/fastapi (docs/en/docs) |
| License | MIT (Copyright (c) 2018 Sebastián Ramírez) |
| Commit | db70c3c1a3369c2a0ae26ceb92239abaf305e17b (2026-12-10) |
| Date downloaded | 2026-12-11 |
| Number of files | 114 markdown files (~900 KB) |
| Folders copied | tutorial, advanced, deployment, how-to, learn + async, python-types, features, environment-variables, fastapi-cli |
| Skipped | release-notes, people, newsletter, contributing, translations (noise) |

File names are flattened: `tutorial/handling-errors.md` -> `tutorial_handling-errors.md`.

Why this dataset: has exact identifiers (HTTPException, Depends, status codes, CLI flags), technical terms, and plain-language explanations, so hybrid vs dense vs BM25 should differ.

Note: code samples appear as include lines like `{* ../../docs_src/... *}`; the code itself lives in the repo's docs_src folder and is not in these files.
