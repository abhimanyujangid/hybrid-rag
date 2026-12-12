# Hybrid RAG Evaluation

The words used to describe the questions that measure retrieval quality over a public document set.

## Language

**Golden question**:
A fixed question whose correct source document and supporting quote are known before retrieval is tuned. It may be used while tuning.
_Avoid_: Test query, sample question

**Held-out question**:
A question of the same kind that is never looked at while tuning, and is used only for the final check.
_Avoid_: Validation question

**Exact-ID question**:
A golden question that hinges on an identifier written in the docs, such as a parameter or class name, where the identifier does not give away which page holds the answer.
_Avoid_: Keyword question

**Paraphrase question**:
A golden question that asks for something without using the identifiers or wording of the page that answers it.
_Avoid_: Semantic question

**Mixed question**:
A golden question that needs both an identifier and an understanding of what is being asked.

**Unanswerable question**:
A plausible question that the document set does not answer.
_Avoid_: Negative question

**Name leak**:
A question that points to its source page just by repeating the page's topic name.

**Sanity question**:
A golden question that is easy on purpose, kept to show that basic retrieval works at all.
