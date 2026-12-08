# Limitations and next steps

## Weakest part of the implementation

The grounding audit uses citation coverage plus lexical token overlap. It can detect missing/invalid citations and obviously unrelated evidence, but it cannot prove semantic entailment or medical correctness. A valid paraphrase can also receive a lower lexical-support score.

## What I would improve next

1. Build a small labelled evaluation set of answer/evidence pairs.
2. Compare the deterministic audit with an entailment model or structured LLM judge.
3. Calibrate thresholds against measured precision/recall instead of hand-selected demo thresholds.
4. Separate educational user preferences from any sensitive health context and define an explicit retention policy.
5. Add integration tests with the LLM and vector store behind mocks/fixtures.
6. Replace the sample dataset with clinically reviewed educational content for any real-world use.

## Security / safety note

This repository is an engineering prototype. The traceability signal is not a clinical safety certification and must not be interpreted as evidence that an answer is medically correct.
