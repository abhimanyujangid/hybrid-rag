```mermaid
flowchart TD
    A(["Run the pipeline"]) --> B["Get the size and overlap"]
    B --> C["Load all documents<br/>(loader.py)"]
    C --> D["Cut them into small parts<br/>(chunker.py)"]
    D --> E["Save the parts to a file<br/>in the data folder"]
    E --> F(["Show a short summary:<br/>how many parts and how big"])
```
