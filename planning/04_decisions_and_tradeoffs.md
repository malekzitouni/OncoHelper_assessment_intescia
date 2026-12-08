# Decisions and trade-offs

## Deterministic audit instead of a second LLM judge

A second LLM could judge semantic entailment more accurately than token overlap, but it would add latency, cost, nondeterminism, another failure mode, and harder unit testing. For this project, the audit is deliberately deterministic.

Trade-off: lexical overlap can under-score valid paraphrases. The result is therefore named an evidence-traceability/grounding signal, not a factuality or medical-correctness score.

## Keep the existing retrieval stack

The v2 improvement is not a retrieval benchmark. Replacing Chroma or SentenceTransformer would increase scope without making the new traceability feature clearer.

## Preserve optional local profile context

The existing profile feature was kept to avoid unrelated product changes. The misleading "stateless / never stores PII" prompt statement was removed, and the UI explicitly warns against entering sensitive information.

## Sample public data instead of bundling private project data

The original knowledge source was not present in the archive. A small safe CSV is bundled so the repository has a reproducible demo path. Real vetted content can be supplied through `ONCOLOGY_DATA_PATH`.

## No deployment work

The application is designed to run locally. Deployment would not materially improve demonstration of the selected feature.
