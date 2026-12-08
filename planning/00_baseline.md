# Baseline (v1)

This repository started from an existing oncology therapeutic-education Q&A prototype developed before the v2 grounding upgrade.

Source archive baseline: `1029b0dcc1d77fea918532afa77a2a97362d5b9c`

## Existing functionality before v2

- LangGraph-based question-answering workflow.
- Chroma vector retrieval with SentenceTransformer embeddings.
- LLM-based relevance filtering.
- Gemini answer generation.
- FastAPI backend.
- Gradio interface.
- Local SQLite profile/context storage.
- Retrieved sources appended to the final response.

## Baseline request flow

`User question -> optional profile context -> vector retrieval -> relevance filtering -> prompt construction -> LLM answer -> source display`

All v2 changes are documented in this `planning/` folder and in the repository history after the imported baseline commit.
