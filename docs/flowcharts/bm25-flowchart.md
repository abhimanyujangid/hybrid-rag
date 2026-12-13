```mermaid
flowchart TD
    A(["You ask a question"]) --> B["Read all the small parts<br/>(chunks.jsonl)"]
    B --> C{"Is the saved search list<br/>ready and up to date?"}
    C -- Yes --> D["Open the saved list"]
    C -- No --> E["Break every part into words<br/>and save a new list"]
    D --> F["Break the question into words<br/>in the same way"]
    E --> F
    F --> G["Give every part a score:<br/>more matching words = higher<br/>rare words count more"]
    G --> H["Sort: best score first"]
    H --> I["Remove parts with no matching word"]
    I --> J(["Show the top 5 parts"])
```
