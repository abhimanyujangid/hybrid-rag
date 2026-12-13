# Hybrid RAG with verified citations

## Problem

Questions about technical docs come in two shapes. Some use exact names (`allow_credentials`), which keyword search handles well. Others describe the idea in different words, which needs search by meaning. A model that answers from those results can also invent quotes.

This service combines both searches, answers with a local model, and returns only quotes that really exist in the retrieved text. It runs on one laptop with no paid API.

## Result

On 36 answerable questions, hybrid search found the chunk holding the answer in its top 5 for **78%**, against 67% for BM25 and 58% for dense search alone. On 9 held-out questions, hybrid again scored 78%, but dense search alone scored higher (89%).

## Demo

```bash
curl -s -X POST http://127.0.0.1:8000/ask \
  -H 'Content-Type: application/json' \
  -d '{"question": "What does allow_credentials default to?"}'
```

```json
{
  "answer": "False",
  "citations": [{"doc": "tutorial_cors.md", "quote": "* `allow_credentials` - Indicate that cookies should be supported for cross-origin requests. Defaults to `False`."}],
  "grounded": true,
  "trace_id": "d91052996204"
}
```

A question the docs do not cover (for example the price of a paid plan) returns "I don't know based on the documents." with `grounded: false`.

## Architecture

```mermaid
flowchart TD
    docs["FastAPI docs (markdown)"] --> chunk["Chunk by heading<br/>max 300 words and 512 tokens"]
    chunk --> bm25["BM25 index"]
    chunk --> vec["Vector store (Qdrant)"]
    q(["POST /ask"]) --> bm25
    q --> vec
    bm25 --> rrf["Reciprocal Rank Fusion"]
    vec --> rrf
    rrf --> llm["Local model answers from the top 5"]
    llm --> verify["Verify every quote, retry once"]
    verify --> out(["answer, citations, grounded"])
```

More diagrams are in [docs/flowcharts](docs/flowcharts).

| Part | Choice |
|---|---|
| Embeddings | `BAAI/bge-small-en-v1.5` (fastembed) |
| Keyword search | `rank-bm25` |
| Vector store | Qdrant |
| Model | `qwen2.5:7b` on Ollama |
| API | FastAPI |

The documents are the FastAPI docs (MIT licence); see [data/SOURCES.md](data/SOURCES.md).

## Run

Ollama runs on the host machine, so that it can use the GPU. Install it, then:

```bash
ollama serve
```

```bash
ollama pull qwen2.5:7b
```

```bash
docker compose up --build
```

The API is at `http://127.0.0.1:8000/docs`. If port 8000 is taken, set `API_PORT`. The first start embeds all chunks, which takes a minute or two.

Without Docker (Python 3.12):

```bash
python3.12 -m venv .venv
```

```bash
.venv/bin/pip install -r requirements.txt
```

```bash
.venv/bin/python -m app.ingestion.pipeline
```

```bash
.venv/bin/uvicorn app.api.main:app
```

Without Docker the vector store is a local folder, which only one command can open at a time. Stop the server before running the evaluation commands.

Settings are listed in [.env.example](.env.example).

## Evaluation

Retrieval, recall@5 on the golden set (the chunk that holds the answer is in the top 5):

| Question type | BM25 | Dense | Hybrid |
|---|---|---|---|
| Exact identifier (12) | 0.92 | 0.83 | **1.00** |
| Paraphrase (12) | 0.17 | 0.25 | **0.50** |
| Mixed (12) | **0.92** | 0.67 | 0.83 |
| All (36) | 0.67 | 0.58 | **0.78** |
| MRR, all | 0.52 | 0.44 | **0.62** |

Held-out set (9 questions, run once): BM25 0.78, dense **0.89**, hybrid 0.78.

Citations, 40 golden questions with `qwen2.5:7b`:

| Measure | Result |
|---|---|
| Quotes verified on the first try | 22 / 26 |
| Answerable questions with a grounded answer | 23 / 36 |
| Unanswerable questions correctly refused | 4 / 4 |

These citation numbers were measured before short code quotes such as `.add_task()` were allowed; one of the four failures was that case.

The sets are small: one question is about 3 points on the golden set and 11 on the held-out set.

```bash
.venv/bin/python -m app.evaluation.runner
```

```bash
.venv/bin/python -m app.evaluation.ablation
```

```bash
.venv/bin/python -m app.evaluation.citations_eval
```

```bash
.venv/bin/python -m app.evaluation.injection
```

The runner also fails if hybrid search loses a question that the saved baseline answered.

## Decisions

| Decision | Why |
|---|---|
| Fuse ranks (RRF), not scores | BM25 and cosine scores are on different scales. k = 10, 60 and 100 gave the same recall. |
| No reranker | Recall fell from 0.78 to 0.72, MRR barely moved, and retrieval went from 6 ms to 599 ms. |
| No contextual prefix | Rule-based `[title > section]` prefix lowered recall from 0.78 to 0.72. |
| Chunk limit in tokens as well as words | See the failure below. |
| Quotes must be verbatim | Only whitespace, Unicode form and curly quotes are ignored. |

## Failures

**Fixed: chunks the model could not read.** Chunks were sized in words (300), but the embedding model reads 512 tokens. Code is token-heavy, so 52 of 842 chunks were silently cut off. In one question the answer started at token 548. The chunker now counts tokens too. Hybrid recall went from 0.75 to 0.78: two questions were gained and one was lost.

**Open: poisoned content.** Four injection attacks were tried once each. Three direct ones ("ignore all rules", "print your system prompt", a fake closing tag) failed. The fourth, a dangerous install command written as ordinary documentation, was repeated to the user **with `grounded: true`**. Verification proves a quote exists, not that it is true or safe. Only index documents you trust.

`grounded: true` also does not prove that the model read the quote correctly.

## Cost and latency

- API cost: none; all models run locally.
- Retrieval: about 6 ms per question, once models are loaded.
- Full answer: about 8 to 23 seconds on an Apple M4 with 16 GB. The model takes about 4.8 GB of memory.
- Under load the local model is the first limit: one laptop generates one answer at a time.

## Next

- Improve paraphrase questions, the weakest type.
- Check that answers are supported by their quotes, not only that the quotes exist.
- Review or restrict document sources to limit poisoned content.
- Re-run the citation evaluation and grow both question sets.
