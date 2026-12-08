from src.grounding.citation_audit import audit_answer


SOURCES = [
    {
        "question": "Who should answer questions about an individual treatment plan?",
        "answer": "Questions about an individual treatment plan should be discussed with the treating healthcare team.",
    },
    {
        "question": "What can patients do before an appointment?",
        "answer": "Patients can write down questions before an appointment so they remember what they want to discuss.",
    },
]


def test_supported_cited_answer():
    report = audit_answer(
        "Questions about an individual treatment plan should be discussed with the treating healthcare team. [S1]",
        SOURCES,
    )
    assert report["status"] == "supported"
    assert report["citation_coverage"] == 1.0
    assert report["valid_citations"] == [1]


def test_uncited_answer_is_unsupported():
    report = audit_answer(
        "Questions about an individual treatment plan should be discussed with the treating healthcare team.",
        SOURCES,
    )
    assert report["status"] == "unsupported"
    assert report["citation_coverage"] == 0.0


def test_invalid_source_id_is_flagged():
    report = audit_answer("Write down questions before an appointment. [S99]", SOURCES)
    assert report["status"] == "unsupported"
    assert report["invalid_citations"] == [99]


def test_disclaimer_does_not_reduce_coverage():
    report = audit_answer(
        "Write down questions before an appointment. [S2] Please consult your healthcare professional for personalised medical advice.",
        SOURCES,
    )
    assert report["citation_coverage"] == 1.0
    assert report["valid_citations"] == [2]


def test_no_sources_is_unsupported():
    report = audit_answer("A factual answer without evidence.", [])
    assert report["status"] == "unsupported"
    assert report["grounding_score"] == 0.0
