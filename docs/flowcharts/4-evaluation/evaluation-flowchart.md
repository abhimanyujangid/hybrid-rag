```mermaid
flowchart TD
    A(["Run the score test"]) --> B["Take the test questions<br/>(we already know the right answers)"]
    B --> C["Search each question 3 ways:<br/>words, meaning, combined"]
    C --> D{"Is the answer in the top 5?"}
    D --> E["Count and show a score table"]
    E --> F{"Is this the final held-out test?"}
    F -- Yes --> G(["Save the totals only"])
    F -- No --> H["Compare with the saved old result"]
    H --> I{"Did the combined search lose<br/>a question it got before?"}
    I -- Yes --> J(["FAIL: something broke"])
    I -- No --> K(["PASS"])
```
