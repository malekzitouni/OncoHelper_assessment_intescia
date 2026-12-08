from typing import Any, Dict

from langchain.schema import HumanMessage

from src.llm_factory.gemini import GoogleGen


def check_relevance(query: str, search_result: Dict[str, Any], llm=None) -> bool:
    """Return True when the retrieved Q&A pair is relevant to the user query."""
    if not search_result:
        return False

    llm = llm or GoogleGen()
    evidence = (
        f"Question: {search_result.get('question', '')}\n"
        f"Answer: {search_result.get('answer', '')}"
    )
    prompt = (
        "Decide whether this retrieved educational evidence is useful for answering the user query.\n"
        "Reply with exactly YES or NO.\n\n"
        f"User query: {query}\n\nRetrieved evidence:\n{evidence}"
    )

    try:
        response = llm([HumanMessage(content=prompt)])
        return response.content.strip().upper().startswith("YES")
    except Exception:
        return False
