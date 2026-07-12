import os
import shutil

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.rag.retriever import build_index_if_needed, retrieve
from app.rag.generator import generate_answer
from app.rag.validator import validate
from app.rag.vectorstore import vector_store
from app.schemas import (
    ChatRequest, ChatResponse, SourceChunk,
    IngestResponse, HealthResponse, DocumentInfo,
)

app = FastAPI(
    title="Nova Bank Loan Advisory Agent API",
    description="RAG-based API that answers loan-related questions grounded in policy documents.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.allowed_origin] if settings.allowed_origin != "*" else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_event():
    build_index_if_needed()


@app.get("/api/health", response_model=HealthResponse)
def health():
    return HealthResponse(
        status="ok",
        documents_indexed=vector_store.total_documents,
        total_chunks=vector_store.total_chunks,
        llm_configured=bool(settings.groq_api_key),
    )


@app.get("/api/documents", response_model=list[DocumentInfo])
def list_documents():
    counts: dict[str, int] = {}
    for chunk in vector_store.chunks:
        counts[chunk.document] = counts.get(chunk.document, 0) + 1
    return [DocumentInfo(filename=k, chunk_count=v) for k, v in sorted(counts.items())]


@app.post("/api/ingest", response_model=IngestResponse)
def ingest_documents(files: list[UploadFile] = File(default=None)):
    """
    Upload new PDF policy documents and rebuild the index.
    Files are stored only in the local `data/raw_docs` folder - never sent to any
    external service during ingestion/embedding (embeddings run locally).
    """
    if files:
        for f in files:
            if not f.filename.lower().endswith(".pdf"):
                raise HTTPException(400, f"Only PDF files are supported: {f.filename}")
            dest = os.path.join(settings.raw_docs_dir, f.filename)
            with open(dest, "wb") as out:
                shutil.copyfileobj(f.file, out)

    build_index_if_needed(force=True)
    return IngestResponse(
        message="Documents ingested and index rebuilt successfully.",
        documents_indexed=vector_store.total_documents,
        total_chunks=vector_store.total_chunks,
    )


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    query = req.query.strip()
    if not query:
        raise HTTPException(400, "Query must not be empty.")

    retrieved = retrieve(query)
    answer = generate_answer(query, retrieved)
    result = validate(answer, retrieved)

    sources = [
        SourceChunk(
            document=chunk.document,
            section=chunk.section,
            text=chunk.text,
            relevance_score=round(score, 3),
        )
        for chunk, score in retrieved
    ]

    return ChatResponse(
        answer=answer,
        grounded=result.grounded,
        confidence=result.confidence,
        sources=sources,
        warning=result.warning,
    )


@app.get("/")
def root():
    return {
        "message": "Nova Bank Loan Advisory Agent API is running.",
        "docs": "/docs",
    }
