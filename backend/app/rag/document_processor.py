"""
Handles loading PDFs and splitting them into overlapping, section-aware chunks
suitable for embedding and retrieval.
"""

import os
import re
from dataclasses import dataclass, field
from typing import List

import pdfplumber

from app.config import settings


@dataclass
class Chunk:
    document: str
    section: str
    text: str
    chunk_id: str = ""


def extract_text_by_page(pdf_path: str) -> List[str]:
    """Extract raw text from each page of a PDF."""
    pages = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            pages.append(text)
    return pages


def guess_section_heading(text: str) -> str:
    """
    Heuristic: the policy PDFs use numbered headings like '2. Eligibility Criteria'.
    Find the most recent such heading preceding/within this chunk of text.
    """
    matches = re.findall(r"(?m)^\s*(\d+\.\s+[A-Z][A-Za-z0-9 ,&/()\-]{3,60})\s*$", text)
    if matches:
        return matches[-1].strip()
    return ""


def chunk_text(text: str, chunk_size: int, overlap: int) -> List[str]:
    """Simple sliding-window character chunker that tries to break on sentence
    boundaries where possible."""
    text = re.sub(r"\n{2,}", "\n", text).strip()
    if not text:
        return []

    chunks = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + chunk_size, n)
        # try to extend to the next sentence boundary for cleaner chunks
        if end < n:
            boundary = text.rfind(". ", start, end)
            if boundary != -1 and boundary > start + chunk_size * 0.5:
                end = boundary + 1
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= n:
            break
        start = max(end - overlap, start + 1)
    return chunks


def process_pdf(pdf_path: str) -> List[Chunk]:
    """Load a PDF, extract text, and produce section-tagged chunks."""
    filename = os.path.basename(pdf_path)
    pages = extract_text_by_page(pdf_path)
    full_text = "\n".join(pages)

    raw_chunks = chunk_text(full_text, settings.chunk_size, settings.chunk_overlap)

    result = []
    running_section = ""
    for i, raw in enumerate(raw_chunks):
        heading = guess_section_heading(raw)
        if heading:
            running_section = heading
        result.append(
            Chunk(
                document=filename,
                section=running_section or "General",
                text=raw,
                chunk_id=f"{filename}::chunk_{i}",
            )
        )
    return result


def process_all_documents(raw_docs_dir: str = None) -> List[Chunk]:
    """Process every PDF in the raw docs directory into chunks."""
    raw_docs_dir = raw_docs_dir or settings.raw_docs_dir
    all_chunks: List[Chunk] = []
    if not os.path.isdir(raw_docs_dir):
        return all_chunks

    for fname in sorted(os.listdir(raw_docs_dir)):
        if fname.lower().endswith(".pdf"):
            path = os.path.join(raw_docs_dir, fname)
            all_chunks.extend(process_pdf(path))
    return all_chunks
