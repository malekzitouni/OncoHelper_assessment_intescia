# Problem and scope

## Problem selected

The original system displayed retrieved sources after generation, but it did not require the model to cite individual factual claims and did not check whether citations were present, valid, or textually related to the cited evidence. That makes it difficult for a user or reviewer to distinguish a grounded answer from an answer that merely has sources attached to it.

## Objective

Improve the existing system into a more transparent grounded-QA prototype by adding explicit source-labelled generation and an automated evidence-traceability audit.

## In scope

- Label retrieved evidence as `[S1]`, `[S2]`, etc.
- Require factual answer sentences to cite the evidence they use.
- Add a deterministic post-generation citation/evidence audit.
- Expose grounding metadata through the API and UI.
- Make the repository reproducible with a small bundled demo dataset.
- Fix misleading or fragile engineering details directly related to the demo (fake confidence score, dependency gaps, Docker path/secrets, noisy retrieval logging).
- Add focused unit tests for the new grounding audit.

## Deliberately out of scope

- Rebuilding the application architecture.
- Multi-agent orchestration.
- Authentication and production identity management.
- Production-grade medical validation.
- A full clinical evaluation dataset.
- Cloud deployment.
- Replacing the original retrieval model or vector database.

The scope is intentionally narrow: one meaningful reliability feature plus the minimum supporting fixes needed to make the feature understandable and demonstrable.
