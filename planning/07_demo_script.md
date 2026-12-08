# Demo script (3–4 minutes)

## 0:00–0:35 — Context and scope

"I started from an existing oncology RAG prototype that already used LangGraph, Chroma, Gemini, FastAPI, and Gradio. For v2 I deliberately focused on one reliability problem rather than rebuilding the application: the old system appended sources, but it did not make individual claims traceable to those sources."

Show `planning/00_baseline.md` and the Git history briefly.

## 0:35–1:20 — What changed

Show the workflow and `src/grounding/citation_audit.py`.

"I changed the generation contract so factual sentences cite stable source IDs such as S1 and S2. After generation, a deterministic LangGraph node checks citation validity, citation coverage, and lexical support against the cited evidence. The API exposes the audit separately from the answer."

## 1:20–2:10 — Working product

Run one question from the bundled demo dataset, for example:

`Why does the assistant show sources?`

Show:

- the answer with `[S#]` citations,
- the rendered sources,
- the evidence-traceability status,
- `/docs` showing structured `grounding` and `sources` fields if time allows.

## 2:10–2:45 — AI-agent development process

"I used ChatGPT as the coding agent. I first asked it to inspect the repository rather than immediately edit code. The audit surfaced several issues: attached-but-unverified sources, a hard-coded confidence of 1.0, a non-reproducible data setup, dependency/container inconsistencies, and privacy wording that did not match the local profile feature. I accepted source traceability as the primary feature and limited the other work to supporting fixes."

Show `planning/02_agent_audit.md` and `planning/04_decisions_and_tradeoffs.md`.

## 2:45–3:15 — Testing and weakest point

Run:

`python -m pytest -q`

Show the five passing tests.

"The weakest part is the lexical support check. It detects missing or clearly unrelated citations, but it is not semantic entailment and definitely not clinical validation. With more time I would evaluate it against labelled answer/evidence pairs and compare it with an entailment model or structured LLM judge."

## 3:15–3:30 — Close

"The main trade-off was choosing a small, testable reliability improvement over adding more agents or infrastructure. The planning artifacts, implementation decisions, limitations, and AI handoff notes are all included in the repository."
