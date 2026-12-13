```mermaid
flowchart TD
    A(["Question"]) --> B["Word search (BM25)<br/>best 20"]
    A --> C["Meaning search (dense)<br/>best 20"]
    B --> D["Combine both lists (RRF)"]
    C --> D
    D --> E{"Is the reranker ON?<br/>(OFF now)"}
    E -- Yes --> F["A second model reads the top 20 again<br/>and changes their order"]
    E -- No --> G(["Ranked parts<br/>the best 5 are used"])
    F --> G
```
