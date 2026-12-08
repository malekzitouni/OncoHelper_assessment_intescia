# AI-assisted repository audit

The coding agent was first asked to inspect the existing repository before modifying code. The audit focused on architecture, retrieval, generation, persistence, configuration, testing, and reproducibility.

## Highest-impact findings

### 1. Sources were attached, not verified

The original final step appended retrieved Q&A pairs after the generated answer. The model was not required to associate individual claims with source IDs, so the presence of a source list did not establish traceability.

Decision: address this as the primary v2 improvement.

### 2. API exposed a fake confidence value

The `/chat` endpoint returned `confidence=1.0` for every answer. This looked authoritative without being computed from evidence or model calibration.

Decision: remove it and expose an explicitly named grounding/traceability signal instead.

### 3. Public repository was not reproducible from the documented steps

The original vector-store initializer expected an Excel file under `data/`, while data files were ignored by Git. A reviewer cloning the repository would not have a default dataset.

Decision: add a small safe demo CSV and allow a real CSV/XLSX path through `ONCOLOGY_DATA_PATH`.

### 4. Dependency/runtime inconsistencies

SQLAlchemy was used but not declared in the original requirements. `langgraph.checkpoint` was listed as if it were a separate package. The Dockerfile copied a `.env` secret and used an import path inconsistent with the source imports.

Decision: fix the minimum dependency and container configuration required for reproducibility and security.

### 5. Privacy wording conflicted with implementation

The original prompt said the interaction was stateless and that PII/PHI was never stored, while the application included a local profile database containing a name and description.

Decision: make the wording accurate. The optional profile remains a local demo feature, but the UI and prompt warn users not to enter sensitive clinical information.

## Agent recommendation accepted

Prioritize source traceability over architectural complexity. The primary feature should be visible in the demo, deterministic enough to test without calling the LLM, and small enough to reason about.
