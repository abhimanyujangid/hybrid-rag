```mermaid
flowchart TD
    A(["Two ranked lists:<br/>word search and meaning search"]) --> B["Each part gets points from each list<br/>higher place = more points<br/>points = 1 / (60 + place)"]
    B --> C["Add the points from both lists"]
    C --> D["Sort: most points first"]
    D --> E(["One combined list<br/>parts found by both rise to the top"])
```
