```mermaid
flowchart TD
    A(["One small part"]) --> B{"Is the prefix ON?<br/>(OFF now)"}
    B -- No --> C(["Search uses only the text"])
    B -- Yes --> D["Make a short note:<br/>title and heading<br/>e.g. CORS > Wildcards"]
    D --> E["Keep the note next to the text,<br/>never inside it"]
    E --> F(["Search uses note + text<br/>Quote check uses only the text"])
```
