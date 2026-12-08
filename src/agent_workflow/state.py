from typing import Any, Dict, List
from typing_extensions import Annotated, TypedDict
from langgraph.graph.message import add_messages


class State(TypedDict, total=False):
    user_input: str
    messages: Annotated[list, add_messages]
    search_results: List[Dict[str, Any]]
    patient_id: int
    patient_name: str
    patient_description: str
    grounding: Dict[str, Any]
    error_state: bool
