from __future__ import annotations

import logging
import os
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from src.agent_workflow.workflow import WorkFlow
from src.helpers.user_memory_manager import UserMemoryManager
from src.models.user_memory import init_db

init_db()
logger = logging.getLogger(__name__)

app = FastAPI(
    title="OncoHelper Grounded QA API",
    version="2.0.0",
    description=(
        "Educational oncology Q&A with retrieval, source-labelled generation, "
        "and deterministic citation/evidence traceability auditing."
    ),
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://127.0.0.1:7860,http://localhost:7860").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)


class ChatMessage(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    patient_id: Optional[int] = Field(default=0, ge=0)


class SourceItem(BaseModel):
    id: str
    question: str
    answer: str
    retrieval_score: Optional[float] = None


class ChatResponse(BaseModel):
    response: str
    source: str = "oncology_knowledge_base"
    grounding: Dict[str, Any]
    sources: List[SourceItem]


class UserMemoryBase(BaseModel):
    name: Optional[str] = Field(default=None, max_length=120)
    description: Optional[str] = Field(default=None, max_length=2000)
    user_id: int = Field(ge=1)


class UserMemoryCreate(UserMemoryBase):
    pass


class UserMemoryUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=120)
    description: Optional[str] = Field(default=None, max_length=2000)


class UserMemoryResponse(UserMemoryBase):
    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


@app.get("/")
async def root():
    return {
        "name": "OncoHelper Grounded QA API",
        "version": "2.0.0",
        "docs": "/docs",
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.post("/user-memories/", response_model=UserMemoryResponse, status_code=status.HTTP_201_CREATED)
def create_user_memory(user_memory: UserMemoryCreate):
    try:
        return UserMemoryManager.create_memory(
            user_id=user_memory.user_id,
            name=user_memory.name,
            description=user_memory.description,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Error creating user memory")
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@app.get("/user-memories/user/{user_id}", response_model=UserMemoryResponse)
def read_user_memory_by_user(user_id: int):
    memory = UserMemoryManager.get_memory_by_user(user_id)
    if not memory:
        raise HTTPException(status_code=404, detail=f"No profile found for user {user_id}")
    return memory


@app.put("/user-memories/user/{user_id}", response_model=UserMemoryResponse)
def update_user_memory_by_user(user_id: int, user_memory: UserMemoryUpdate):
    try:
        updated = UserMemoryManager.update_memory(
            user_id=user_id,
            name=user_memory.name,
            description=user_memory.description,
        )
        if not updated:
            raise HTTPException(status_code=404, detail=f"No profile found for user {user_id}")
        return updated
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Error updating user memory")
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@app.delete("/user-memories/user/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user_memory_by_user(user_id: int):
    if not UserMemoryManager.delete_memory(user_id):
        raise HTTPException(status_code=404, detail=f"No profile found for user {user_id}")
    return None


@app.post("/chat", response_model=ChatResponse)
async def chat(message: ChatMessage):
    """Run the grounded Q&A workflow and expose evidence metadata separately."""
    try:
        workflow = WorkFlow(thread_id=str(uuid.uuid4()))
        result = workflow(message=message.message, patient_id=message.patient_id or 0)
        messages = result.get("messages", [])
        if not messages:
            raise HTTPException(status_code=500, detail="No response generated")

        response_text = getattr(messages[-1], "content", str(messages[-1]))
        sources = [
            SourceItem(
                id=f"S{index}",
                question=item.get("question", ""),
                answer=item.get("answer", ""),
                retrieval_score=item.get("retrieval_score"),
            )
            for index, item in enumerate(result.get("search_results", []), start=1)
        ]
        grounding = result.get("grounding") or {
            "status": "unsupported",
            "grounding_score": 0.0,
            "citation_coverage": 0.0,
            "note": "No grounding audit was available for this response.",
        }
        return ChatResponse(response=response_text, grounding=grounding, sources=sources)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Chat request failed")
        raise HTTPException(status_code=500, detail="The grounded Q&A workflow failed") from exc
