```mermaid
flowchart TD
    A(["You ask a question"]) --> B["Read all the small parts<br/>(chunks.jsonl)"]
    B --> C{"Are the saved numbers<br/>ready and up to date?"}
    C -- Yes --> D["Open the saved numbers"]
    C -- No --> E["The model turns every part<br/>into a list of numbers<br/>(its meaning), then saves them"]
    D --> F["The same model turns the question<br/>into numbers"]
    E --> F
    F --> G["Compare the question with every part:<br/>closer numbers = closer meaning"]
    G --> H["Sort: closest first"]
    H --> I(["Show the top 5 parts"])
```
