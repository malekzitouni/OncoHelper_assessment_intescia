# Implementation plan

1. Preserve the original project as the baseline.
2. Label retrieved evidence with stable IDs (`S1`, `S2`, ...).
3. Update the generation prompt so each factual sentence must cite one or more valid source IDs.
4. Add a post-generation `grounding_audit` LangGraph node.
5. Implement the audit as a deterministic module:
   - parse citations,
   - detect invalid source IDs,
   - measure citation coverage,
   - estimate lexical support against cited evidence,
   - return sentence-level diagnostics and an overall status.
6. Keep the audit metadata separate from the medical answer in the API while also rendering a concise traceability summary for the demo UI.
7. Remove the hard-coded `confidence=1.0` response.
8. Add a bundled sample dataset and configurable external dataset path.
9. Correct requirements, Docker secret handling/import path, and retrieval debug output.
10. Add focused unit tests for supported, uncited, invalid-citation, disclaimer, and no-source cases.
11. Document trade-offs, limitations, and run instructions.

## Success criteria

- A generated answer can reference evidence as `[S1]`, `[S2]`, etc.
- The system exposes `supported`, `partial`, or `unsupported` traceability status.
- Invalid or missing citations are observable rather than silently accepted.
- The grounding audit is unit-testable without an API key.
- A reviewer can initialize the demo knowledge base from the public repository.
