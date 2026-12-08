import os
from typing import Any, Dict

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from src.config.logs import get_logger
from src.grounding import audit_answer
from src.helpers.document_retriever import search_qa
from src.helpers.relevance_checker import check_relevance
from src.helpers.user_memory_manager import UserMemoryManager
from src.llm_factory.gemini import GoogleGen
from src.models.user_memory import init_db

init_db()
logger = get_logger(__name__)
current_dir = os.path.dirname(os.path.abspath(__file__))


class Nodes:
    def __init__(self):
        self.llm_obj = GoogleGen()
        logger.info("Workflow nodes initialized")

    def initiate_state(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Load optional locally stored profile context."""
        state["patient_name"] = ""
        state["patient_description"] = ""
        patient_id = state.get("patient_id", 0)

        if patient_id and int(patient_id) > 0:
            try:
                patient_info = UserMemoryManager.get_memory_by_user(int(patient_id))
                if patient_info:
                    state["patient_name"] = patient_info.get("name", "") or ""
                    state["patient_description"] = patient_info.get("description", "") or ""
            except Exception as exc:
                # Personalization must never prevent the core educational Q&A flow.
                logger.warning("Could not load optional profile context: %s", exc)
        return state

    def document_retriever(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Retrieve candidate Q&A evidence from the local Chroma knowledge base."""
        try:
            results = search_qa(state["user_input"])
            state["search_results"] = results
            if not results:
                state["messages"].append(
                    AIMessage(
                        content=(
                            "I couldn't find relevant information in the configured knowledge base. "
                            "Please rephrase the question or consult your healthcare professional."
                        )
                    )
                )
            return state
        except Exception as exc:
            logger.exception("Document retrieval failed")
            state["error_state"] = True
            state["search_results"] = []
            state["messages"].append(
                AIMessage(content="I couldn't access the knowledge base. Please try again later.")
            )
            return state

    def relevance_checker(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Use the LLM to remove retrieved items that are not relevant to the question."""
        if not state.get("search_results"):
            return state

        try:
            checked = []
            for result in state["search_results"]:
                candidate = dict(result)
                candidate["is_relevant"] = check_relevance(
                    state["user_input"], candidate, llm=self.llm_obj
                )
                if candidate["is_relevant"]:
                    checked.append(candidate)
            state["search_results"] = checked

            if not checked:
                state["messages"].append(
                    AIMessage(
                        content=(
                            "The retrieved material was not sufficiently relevant to answer that question. "
                            "Please rephrase it or consult your healthcare professional."
                        )
                    )
                )
            return state
        except Exception:
            logger.exception("Relevance checking failed")
            state["error_state"] = True
            state["search_results"] = []
            state["messages"].append(
                AIMessage(content="I couldn't validate the retrieved evidence. Please try again later.")
            )
            return state

    def prepare_prompt(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Build a source-labelled prompt so generated claims can be audited."""
        try:
            prompt_path = os.path.abspath(
                os.path.join(current_dir, "..", "prompts", "guidelines.txt")
            )
            with open(prompt_path, "r", encoding="utf-8") as handle:
                template = handle.read()

            source_blocks = []
            for index, result in enumerate(state.get("search_results", []), start=1):
                source_blocks.append(
                    f"[S{index}]\nQuestion: {result.get('question', '')}\n"
                    f"Answer: {result.get('answer', '')}"
                )

            system_content = template.format(
                sources="\n\n".join(source_blocks),
                question=state["user_input"],
                patient_name=state.get("patient_name", ""),
                patient_description=state.get("patient_description", ""),
            )
            return {
                "messages": [
                    SystemMessage(content=system_content),
                    HumanMessage(content=state["user_input"]),
                ]
            }
        except Exception:
            logger.exception("Prompt preparation failed")
            return {
                "error_state": True,
                "messages": [AIMessage(content="I couldn't prepare the grounded request. Please try again.")],
            }

    def agent(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Generate the answer from the source-labelled context."""
        try:
            return {"messages": [self.llm_obj.llm.invoke(state["messages"])]}
        except Exception:
            logger.exception("Generation failed")
            return {
                "error_state": True,
                "messages": [AIMessage(content="I couldn't generate a response. Please try again later.")],
            }

    def grounding_audit(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Audit citation coverage and lexical support after generation."""
        messages = state.get("messages", [])
        if not messages:
            return {"grounding": audit_answer("", state.get("search_results", []))}

        answer = getattr(messages[-1], "content", str(messages[-1]))
        report = audit_answer(answer, state.get("search_results", []))
        logger.info(
            "Grounding audit: status=%s score=%.3f coverage=%.3f",
            report["status"],
            report["grounding_score"],
            report["citation_coverage"],
        )
        return {"grounding": report}

    def final_state(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Attach human-readable evidence references without hiding the audit metadata."""
        if not state.get("messages"):
            return state

        last_message = state["messages"][-1]
        answer = getattr(last_message, "content", str(last_message))
        sources = state.get("search_results", [])

        if sources:
            rendered_sources = []
            for index, result in enumerate(sources, start=1):
                rendered_sources.append(
                    f"[S{index}] {result.get('question', '').strip()}\n"
                    f"Evidence: {result.get('answer', '').strip()}"
                )
            answer += "\n\nSources consulted:\n" + "\n\n".join(rendered_sources)

        grounding = state.get("grounding")
        if grounding:
            answer += (
                "\n\nEvidence traceability: "
                f"{grounding['status'].upper()} "
                f"(score {grounding['grounding_score']:.2f}, "
                f"citation coverage {grounding['citation_coverage']:.0%}). "
                "This automated signal checks source traceability, not medical correctness."
            )

        state["messages"][-1] = AIMessage(content=answer)
        return state
