```mermaid
flowchart TD
    A(["load_documents(folder)"]) --> B["Find all *.md files, sorted by name"]
    B --> C["documents = empty list"]
    C --> D{"Any file left?"}
    D -- Yes --> E["Read the file as UTF-8"]
    E --> F["Remove front matter<br/>(--- block at the top, if present)"]
    F --> G{"H1 heading found?"}
    G -- Yes --> H["title = clean_heading(H1)<br/>removes { #anchor }"]
    G -- No --> I["title = file name without .md"]
    H --> J["Append {document, title, text}"]
    I --> J
    J --> D
    D -- No --> K(["Return documents"])
```
