```mermaid
flowchart TD
    A(["A quote from the AI model"]) --> B{"At least 3 words?"}
    B -- No --> X(["Fake"])
    B -- Yes --> C["Ignore differences in spaces,<br/>line breaks and curly quote marks"]
    C --> D{"Is it written exactly like this<br/>in a found part of the same file?"}
    D -- Yes --> E(["Real"])
    D -- No --> X
```
