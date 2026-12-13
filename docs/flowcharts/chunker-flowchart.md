```mermaid
flowchart TD
    start(["Take one document"]) --> check{"Are the settings OK?<br/>size more than 0,<br/>repeat smaller than size"}
    check -- No --> stop(["Stop and show an error"])
    check -- Yes --> line

    subgraph S1["Step 1: Cut at headings"]
        line["Read the next line"] --> code{"Is it inside a code example?"}
        code -- Yes --> more
        code -- No --> head{"Is it a heading?<br/>(#, ## or ###)"}
        head -- Yes --> newp["Start a new piece here<br/>Remember the path,<br/>e.g. Handling Errors > Raise an error"]
        head -- No --> more
        newp --> more{"More lines?"}
    end

    more -- Yes --> line
    more -- No --> small

    subgraph S2["Step 2: Fix small pieces"]
        small{"Is a piece under 40 words,<br/>and has a neighbour?"}
        small -- Yes --> last{"Is it the last piece?"}
        last -- No --> next["Join it with the next piece"]
        last -- Yes --> prev["Join it with the previous piece"]
        next --> name["Use the heading of the bigger part"]
        prev --> name
    end

    small -- No --> big
    name --> small

    subgraph S3["Step 3: Cut big pieces"]
        big{"Is a piece over 300 words?"}
        big -- No --> one["Keep it as one part"]
        big -- Yes --> cut["Take the first 300 words"]
        cut --> again["Take the next part (up to 300 words),<br/>starting 50 words before the last one ended"]
        again --> left{"Words still left?"}
        left -- Yes --> again
    end

    one --> tok
    left -- No --> tok
    tok{"Is a part over 512 tokens?<br/>(more than the model can read)"}
    tok -- Yes --> short["Make that part shorter until it fits,<br/>the rest goes to the next part"]
    tok -- No --> label
    short --> label

    subgraph S4["Step 4: Label every part"]
        label["Copy the text exactly as written"] --> tags["Add:<br/>ID (file-001, file-002, ...)<br/>file name<br/>title<br/>heading path<br/>page (empty, these files have no pages)"]
    end

    tags --> done(["List of small parts, ready for search"])
```
