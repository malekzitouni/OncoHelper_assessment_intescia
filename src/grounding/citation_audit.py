"""Deterministic citation and evidence-coverage audit for generated answers.

This module intentionally does not claim to establish medical truth. It checks whether
factual-looking answer sentences contain valid source citations and whether those
sentences have lexical support in the cited retrieved evidence. The signal is designed
for transparency, testing, and failure detection; it is not a clinical validation layer.
"""
from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Sequence, Set

_CITATION_RE = re.compile(r"\[S(\d+)\]", re.IGNORECASE)
_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+|\n+")
_TOKEN_RE = re.compile(r"[a-zA-Z0-9]+")

# Small stop-word set keeps the implementation dependency-free and deterministic.
_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "but", "by",
    "can", "could", "did", "do", "does", "for", "from", "had", "has", "have",
    "he", "her", "hers", "him", "his", "i", "if", "in", "into", "is", "it",
    "its", "may", "might", "more", "most", "not", "of", "on", "or", "our",
    "should", "so", "than", "that", "the", "their", "them", "there", "these",
    "they", "this", "those", "to", "was", "we", "were", "what", "when", "where",
    "which", "who", "will", "with", "would", "you", "your",
}

# Sentences matching these patterns are generally non-factual framing/disclaimer text and
# therefore do not count against citation coverage.
_EXEMPT_PATTERNS = (
    "i understand",
    "i'm sorry",
    "i am sorry",
    "thank you for",
    "please consult your healthcare professional",
    "please consult your health care professional",
    "please speak with your healthcare professional",
    "for personalised medical advice",
    "for personalized medical advice",
)


def _tokens(text: str) -> Set[str]:
    return {
        token.lower()
        for token in _TOKEN_RE.findall(text)
        if len(token) > 2 and token.lower() not in _STOPWORDS
    }


def _split_sentences(text: str) -> List[str]:
    # Models sometimes emit "claim. [S1]" and sometimes "claim [S1].".
    # Normalize the first form so the citation stays attached to the claim.
    normalized = re.sub(
        r"([.!?])\s*((?:\[S\d+\]\s*)+)",
        lambda match: f" {match.group(2).strip()}{match.group(1)} ",
        text.strip(),
        flags=re.IGNORECASE,
    )
    return [part.strip() for part in _SENTENCE_RE.split(normalized) if part.strip()]


def _source_text(source: Dict[str, Any]) -> str:
    return f"{source.get('question', '')} {source.get('answer', '')}".strip()


def _is_exempt(sentence: str) -> bool:
    lowered = sentence.lower()
    return any(pattern in lowered for pattern in _EXEMPT_PATTERNS)


def _lexical_support(sentence: str, source: Dict[str, Any]) -> float:
    claim_tokens = _tokens(_CITATION_RE.sub("", sentence))
    if not claim_tokens:
        return 1.0
    evidence_tokens = _tokens(_source_text(source))
    if not evidence_tokens:
        return 0.0
    return len(claim_tokens & evidence_tokens) / len(claim_tokens)


def audit_answer(
    answer: str,
    sources: Sequence[Dict[str, Any]],
    *,
    support_threshold: float = 0.20,
) -> Dict[str, Any]:
    """Audit an answer's source traceability.

    Returns a JSON-serializable report with citation coverage, invalid citations, a
    conservative support score, and sentence-level diagnostics.

    The lexical score is deliberately a *grounding signal*, not a truth score. A
    paraphrase can score lower even when it is semantically correct.
    """
    source_map = {index: source for index, source in enumerate(sources, start=1)}
    sentences = _split_sentences(answer)
    details: List[Dict[str, Any]] = []
    factual_count = 0
    cited_count = 0
    supported_count = 0
    support_scores: List[float] = []
    valid_ids: Set[int] = set()
    invalid_ids: Set[int] = set()

    for sentence in sentences:
        cited_ids = [int(match) for match in _CITATION_RE.findall(sentence)]
        sentence_valid = [source_id for source_id in cited_ids if source_id in source_map]
        sentence_invalid = [source_id for source_id in cited_ids if source_id not in source_map]
        valid_ids.update(sentence_valid)
        invalid_ids.update(sentence_invalid)

        exempt = _is_exempt(sentence)
        if exempt:
            details.append({
                "sentence": sentence,
                "status": "exempt",
                "citations": sentence_valid,
                "support_score": None,
            })
            continue

        factual_count += 1
        if sentence_valid:
            cited_count += 1
            score = max(_lexical_support(sentence, source_map[source_id]) for source_id in sentence_valid)
            support_scores.append(score)
            status = "supported" if score >= support_threshold else "weak_support"
            if status == "supported":
                supported_count += 1
        else:
            score = 0.0
            support_scores.append(score)
            status = "invalid_citation" if sentence_invalid else "uncited"

        details.append({
            "sentence": sentence,
            "status": status,
            "citations": sentence_valid,
            "invalid_citations": sentence_invalid,
            "support_score": round(score, 3),
        })

    citation_coverage = cited_count / factual_count if factual_count else 1.0
    supported_coverage = supported_count / factual_count if factual_count else 1.0
    average_support = sum(support_scores) / len(support_scores) if support_scores else 1.0

    # Weight explicit citation coverage more heavily than lexical overlap. This makes
    # the signal predictable while still flagging citations whose text appears unrelated.
    grounding_score = 0.65 * citation_coverage + 0.35 * average_support
    if invalid_ids or citation_coverage < 0.50:
        status = "unsupported"
    elif supported_coverage >= 0.75 and grounding_score >= 0.70:
        status = "supported"
    else:
        status = "partial"

    if not sources:
        status = "unsupported"
        grounding_score = 0.0
        citation_coverage = 0.0 if factual_count else 1.0
        supported_coverage = 0.0 if factual_count else 1.0

    return {
        "status": status,
        "grounding_score": round(grounding_score, 3),
        "citation_coverage": round(citation_coverage, 3),
        "supported_sentence_coverage": round(supported_coverage, 3),
        "valid_citations": sorted(valid_ids),
        "invalid_citations": sorted(invalid_ids),
        "sentence_count": factual_count,
        "details": details,
        "method": "citation_coverage_plus_lexical_support",
        "note": (
            "This is a deterministic grounding signal, not a medical-truth or factuality score. "
            "Semantic paraphrases may receive lower lexical-support scores."
        ),
    }
