# Validation checklist

The v2 changes are validated at three levels.

## Static validation

- Compile all Python modules with `python -m compileall src tests`.
- Confirm no secret is embedded in tracked configuration.
- Confirm the Dockerfile no longer copies `.env`.

## Unit validation

`tests/test_citation_audit.py` covers:

- a supported answer with a valid citation,
- an uncited factual answer,
- an invalid source ID,
- a non-factual healthcare disclaimer that should not reduce coverage,
- a response with no available evidence.

Run with:

```bash
python -m pytest -q
```

## Manual end-to-end validation

With a Gemini API key configured:

1. Initialize the vector store.
2. Start FastAPI.
3. Start Gradio.
4. Ask a question represented in the bundled demo knowledge base.
5. Confirm the answer includes `[S#]` citations.
6. Confirm the UI shows an evidence-traceability status.
7. Inspect `/docs` and confirm `/chat` exposes `grounding` and `sources` metadata.

## Validation performed in the agent workspace

- `python -m compileall -q src tests` — passed.
- `python -m pytest -q` — **5 passed**.
- Secret-pattern scan — no embedded Gemini API key found.
- Legacy broken modules removed from the runtime tree.

A full live Gemini/Chroma end-to-end run was not executed in the agent's sandbox workspace because the required third-party runtime packages and API key were not available there. The repository includes the exact local run steps for that final manual check before release.
