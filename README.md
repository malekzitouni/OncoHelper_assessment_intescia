# OncoHelper — Grounded Oncology Education Q&A

OncoHelper is a retrieval-augmented educational Q&A prototype for oncology information. It retrieves trusted Q&A material from a local knowledge base, filters irrelevant evidence, generates an answer with explicit source citations, and runs a post-generation evidence-traceability audit.

> **Important:** this is an engineering prototype for educational use. It does not diagnose, prescribe, or replace a healthcare professional. The automated grounding score measures source traceability, not medical correctness.

## Project brief

This project was built around an AI-assisted development brief: **build or improve a small software project using coding agents, keep the scope tight, and be able to explain the judgment and process behind it.** The brief asked for:

- Heavy use of at least one coding agent or AI development tool during the build.
- Planning notes, handoff files and task breakdowns kept in a `planning/` folder.
- A short README covering what was built, how to run it, and the trade-offs made.
- Exported coding-agent session logs where the tool supports it.
- A demo covering: what the project does, which AI tools were used, how the agent helped plan / implement / debug / refactor, what was added or fixed, what was cut to stay focused, and the weakest part plus what to improve next.

OncoHelper is a good fit for that brief because it is an existing retrieval/agent-orchestration prototype (LangGraph, Chroma, Gemini, FastAPI, Gradio, SQLite) with one clear, bounded weakness to fix: **sources were attached to answers, but no individual claim was traceable to them.**

The result is **claim-level source traceability**: factual answer sentences must cite retrieved evidence as `[S1]`, `[S2]`, etc., and a deterministic audit then checks citation validity, citation coverage, and lexical support against the cited evidence.

Planning artifacts are in [`planning/`](planning/) and the coding-agent task summary is in [`agent_logs/`](agent_logs/).

## What changed in v2 (grounding upgrade)

- Added stable source IDs to retrieved evidence.
- Updated the prompt so factual claims must include `[S#]` citations.
- Added a deterministic `grounding_audit` node to the LangGraph workflow.
- Added sentence-level diagnostics for missing, invalid, or weakly supported citations.
- Exposed `grounding` and structured `sources` in the `/chat` API response.
- Removed the original hard-coded `confidence=1.0` field.
- Updated the Gradio UI to display the evidence-traceability result.
- Added a small public demo dataset and configurable `ONCOLOGY_DATA_PATH`.
- Fixed dependency gaps and Docker secret/import-path issues.
- Added focused unit tests for the new audit.

## How the AI coding agent was used

ChatGPT acted as the coding agent: it audited the original archive for risks, proposed the scope, implemented the changes, wrote the tests and drafted the planning notes. The handoff artifacts (`planning/00_baseline.md` → `planning/08_release_checklist.md`) record the baseline, the agent audit, the plan, decisions and trade-offs, validation and limitations. A raw platform session export was not available, so [`agent_logs/`](agent_logs/) holds a summary of the agent tasks rather than a verbatim transcript.

## Architecture

```text
User question
    |
    v
Optional local profile context
    |
    v
Chroma retrieval
    |
    v
LLM relevance filter
    |
    v
Source-labelled evidence [S1..Sn]
    |
    v
Gemini grounded generation
    |
    v
Citation / grounding audit
    |        \
    |         -> citation coverage
    |         -> invalid citations
    |         -> lexical support signal
    v
Answer + sources + traceability metadata
    |
    +--> FastAPI
    +--> Gradio UI
```

The grounding audit is deliberately deterministic. It is designed to make missing/invalid source attribution visible and testable; it does **not** claim to verify medical truth.

## Repository structure

```text
.
├── agent_logs/                 # AI coding-agent task summary
├── data/
│   └── sample_oncology_qa.csv  # small safe demo knowledge base
├── planning/                   # planning notes and AI-agent handoff artifacts
├── src/
│   ├── agent_workflow/         # LangGraph orchestration
│   ├── grounding/              # new citation/evidence audit
│   ├── helpers/                # retrieval, relevance, vector-store setup
│   ├── llm_factory/            # Gemini adapter
│   ├── server/                 # FastAPI
│   └── user_interface/         # Gradio
└── tests/                      # focused audit tests
```

## Quick start

### 1. Create the environment

Python 3.11 is recommended.

```bash
python -m venv .venv
```

Activate it, then install dependencies:

```bash
pip install -r requirements.txt
```

For tests:

```bash
pip install -r requirements-dev.txt
```

### 2. Configure Gemini

```bash
cp .env.example .env
```

Set:

```text
GEMINI_API_KEY=your_key_here
```

No API key is committed to the repository.

### 3. Initialize the knowledge base

The repository includes a small demo CSV so the setup is reproducible:

```bash
python -m src.helpers.init_vectorstore
```

To use a different vetted CSV or Excel file containing `Question` and `Answer` columns:

```bash
export ONCOLOGY_DATA_PATH=/absolute/path/to/data_oncology.xlsx
python -m src.helpers.init_vectorstore
```

### 4. Start the API

```bash
uvicorn src.server.app:app --reload
```

Open `http://127.0.0.1:8000/docs` for the generated API documentation.

### 5. Start the UI

In another terminal:

```bash
python -m src.user_interface.app
```

Open `http://127.0.0.1:7860`.

## Example API shape

`POST /chat`

```json
{
  "message": "Why does the assistant show sources?",
  "patient_id": 0
}
```

The response exposes the generated answer, consulted evidence, and the audit separately:

```json
{
  "response": "... [S1] ...",
  "source": "oncology_knowledge_base",
  "grounding": {
    "status": "supported",
    "grounding_score": 0.84,
    "citation_coverage": 1.0,
    "valid_citations": [1]
  },
  "sources": [
    {
      "id": "S1",
      "question": "...",
      "answer": "...",
      "retrieval_score": 0.91
    }
  ]
}
```

The numeric values above are illustrative; actual values depend on the generated answer and retrieved evidence.

## Tests

The new grounding audit can be tested without a Gemini key:

```bash
python -m pytest -q
```

The tests cover valid citation support, uncited claims, invalid citations, disclaimer handling, and missing evidence.

Static syntax check:

```bash
python -m compileall src tests
```

## Technical decisions and trade-offs

This project deliberately does **not** add another LLM judge. A second model could reason about semantic entailment better, but it would increase latency, cost, nondeterminism, and test complexity. The deterministic audit instead checks explicit citation coverage and a conservative lexical-support signal.

This means a semantically valid paraphrase can receive a lower support score. For that reason, the result is labelled **evidence traceability**, not factuality, confidence, or medical correctness. The limitation and next steps are documented in [`planning/06_limitations_and_next_steps.md`](planning/06_limitations_and_next_steps.md).

The existing Chroma/SentenceTransformer retrieval stack was retained because replacing it was not necessary to demonstrate the selected reliability improvement.

## Demo path

A short demo can show:

1. The original problem: sources were previously appended without claim-level attribution.
2. The new source-labelled prompt and `grounding_audit` LangGraph node.
3. A working Q&A request showing `[S#]` citations and the traceability result.
4. One unit test that intentionally passes an invalid or missing citation and shows it being flagged.
5. The trade-off: deterministic, testable audit versus a more expensive semantic LLM judge.
6. The weakest point: lexical support is not semantic entailment or clinical validation.

## Baseline and history

The original (pre-v2) project is the baseline commit in the Git history:

```text
1029b0dcc1d77fea918532afa77a2a97362d5b9c
```

The imported baseline and the v2 grounding changes are kept as separate commits so the delta is easy to review (`git log --oneline`).

## Known limitations

- The audit measures **source traceability**, not medical correctness; lexical support is not semantic entailment.
- Unit tests run without an API key, but a full answer requires a Gemini key and the vector store initialised locally.
- The bundled dataset is a small safe demo set, not clinically reviewed content.

## License

The original project license is preserved in [`LICENSE`](LICENSE).
