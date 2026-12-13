```mermaid
flowchart TD
    subgraph A["A) INGESTION (offline, run once per doc set)"]
        docs["Public docs (no private data)"] --> chunk["Chunk with overlap + keep title/section"]
        chunk --> ctx["Add short context prefix (50-100 tok)"]
        ctx --> dense_idx["Embed -> vector index (Chroma/Qdrant)"]
        ctx --> bm25_idx["BM25 keyword index"]
    end

    subgraph B["B) QUERY (online, every request)"]
        q(["User question"]) --> api["FastAPI POST /ask"]
        api --> dsearch["Dense search (paraphrases)"]
        api --> bsearch["BM25 search (exact codes e.g. TS-999)"]
        dsearch --> rrf["Fuse ranks with RRF (k~60)"]
        bsearch --> rrf
        rrf --> rerank["Rerank top 20-50 (add later)"]
        rerank --> llm["LLM answers using only retrieved chunks"]
        llm --> ver["Citation check: quote must exist verbatim"]
        ver --> resp(["Answer + verified citations"])
    end

    subgraph C["C) EVAL + OBSERVABILITY (every change)"]
        gold["Golden set 30-50 Qs + right source"] --> eval["Eval script"]
        eval --> table["recall@5: dense vs BM25 vs hybrid"]
        table --> gate{"Regression gate (no old Q may break)"}
        log["Log: model, tokens, latency, cost, trace id"] -.-> inj["Injection test: doc says 'ignore rules'"]
    end

    dense_idx -. reads .-> dsearch
    bm25_idx -. reads .-> bsearch

    subgraph P["PROCESS WE FOLLOW"]
        p1["1. Build golden set FIRST (before tuning)"] --> p2["2. Dense only -> add BM25 -> add RRF -> measure each step"]
        p2 --> p3["3. Add contextual prefix, then reranker only if eval shows misses"]
        p3 --> p4["4. Never show a citation that is not verified verbatim"]
        p4 --> p5["5. Docker one-command run, config-driven model names, no raw private text in logs"]
        p5 --> p6["6. Done = table with 3 recall@5 numbers + 1 hybrid-win question + README scorecard >= 7/8"]
    end
```
