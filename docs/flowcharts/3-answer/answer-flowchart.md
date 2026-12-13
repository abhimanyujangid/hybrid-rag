```mermaid
flowchart TD
    A(["You ask a question"]) --> B["Search and get the best 5 parts"]
    B --> C["Give the question and the 5 parts to the AI model<br/>Rule: answer only from these parts"]
    C --> D{"Does the model find<br/>the answer in them?"}
    D -- No --> X(["Say: I don't know"])
    D -- Yes --> E["The model writes an answer<br/>and copies the lines it used (quotes)"]
    E --> F["The code checks every quote"]
    F --> G["Remove the fake quotes"]
    G --> H{"Were all quotes real,<br/>and at least one?"}
    H -- Yes --> I(["Show the answer<br/>grounded = true"])
    H -- No --> J{"Already tried twice?"}
    J -- No --> K["Ask the model again<br/>and tell it which quotes were wrong"]
    K --> C
    J -- Yes --> L(["Show the answer with real quotes only<br/>grounded = false (do not trust it fully)"])
```
