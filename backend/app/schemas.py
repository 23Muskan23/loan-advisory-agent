from typing import List, Optional
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    session_id: Optional[str] = "default"


class SourceChunk(BaseModel):
    document: str
    section: Optional[str] = None
    text: str
    relevance_score: float


class ChatResponse(BaseModel):
    answer: str
    grounded: bool
    confidence: str  # "high" | "medium" | "low" | "not_found"
    sources: List[SourceChunk]
    warning: Optional[str] = None


class DocumentInfo(BaseModel):
    filename: str
    chunk_count: int


class IngestResponse(BaseModel):
    message: str
    documents_indexed: int
    total_chunks: int


class HealthResponse(BaseModel):
    status: str
    documents_indexed: int
    total_chunks: int
    llm_configured: bool
