from typing import Any, Dict, Optional

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import StateGraph

from src.agent_workflow.nodes import Nodes
from src.agent_workflow.state import State
from src.config.logs import get_logger

logger = get_logger(__name__)


class WorkFlow:
    """LangGraph workflow for retrieval-grounded oncology education Q&A."""

    def __init__(self, thread_id: str = "default"):
        try:
            self.nodes = Nodes()
            graph = StateGraph(State)
            self.workflow = graph
            self._setup_nodes()
            self._setup_edges()
            self.workflow = graph.compile(checkpointer=MemorySaver())
            self.config = {"configurable": {"thread_id": thread_id}}
        except Exception as exc:
            logger.error("Failed to initialize workflow: %s", exc)
            raise

    def _setup_nodes(self) -> None:
        self.workflow.add_node("initiate_state", self.nodes.initiate_state)
        self.workflow.add_node("document_retriever", self.nodes.document_retriever)
        self.workflow.add_node("relevance_checker", self.nodes.relevance_checker)
        self.workflow.add_node("prepare_prompt", self.nodes.prepare_prompt)
        self.workflow.add_node("agent", self.nodes.agent)
        self.workflow.add_node("grounding_audit", self.nodes.grounding_audit)
        self.workflow.add_node("final_state", self.nodes.final_state)

    def _setup_edges(self) -> None:
        self.workflow.add_edge("__start__", "initiate_state")
        self.workflow.add_edge("initiate_state", "document_retriever")
        self.workflow.add_edge("document_retriever", "relevance_checker")
        self.workflow.add_conditional_edges(
            "relevance_checker",
            self.condition_function,
            {True: "prepare_prompt", False: "final_state"},
        )
        self.workflow.add_edge("prepare_prompt", "agent")
        self.workflow.add_edge("agent", "grounding_audit")
        self.workflow.add_edge("grounding_audit", "final_state")
        self.workflow.add_edge("final_state", "__end__")

    def __call__(self, message: str, patient_id: int = 0) -> Dict[str, Any]:
        return self.workflow.invoke(
            {
                "user_input": message,
                "patient_id": patient_id or 0,
                "messages": [],
                "search_results": [],
                "grounding": {},
                "error_state": False,
            },
            self.config,
        )

    def return_state_value(self, state_name: str) -> Optional[list]:
        try:
            state = self.workflow.get_state(self.config)
            if not state or state_name not in state.values:
                return None
            value = state.values[state_name]
            return list(value) if isinstance(value, (list, tuple)) else [value]
        except Exception as exc:
            logger.error("Error returning state value: %s", exc)
            return None

    @staticmethod
    def condition_function(state: Dict[str, Any]) -> bool:
        """Continue to generation only when at least one result passed relevance checking."""
        return any(result.get("is_relevant", False) for result in state.get("search_results", []))
