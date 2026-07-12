"""
Validates generated answers against the retrieved context before they are
returned to the user, to reduce the risk of hallucinated or unsupported
numbers/claims slipping through.

This is a lightweight, explainable rule-based validator (not another LLM call)
so it stays fast, cheap, and deterministic:
  1. Citation check - does the answer reference [Source N] at all?
  2. Numeric grounding - do numbers mentioned in the answer (%, INR amounts,
     months, scores) actually appear somewhere in the retrieved context?
  3. Retrieval strength - was the top retrieval score high enough to trust?
"""

import re
from dataclasses import dataclass
from typing import List, Tuple

from app.config import settings
from app.rag.document_processor import Chunk

NUMBER_PATTERN = re.compile(r"\d+(?:,\d+)*(?:\.\d+)?%?")
# Matches a citation bracket in either "[Source 4]" or "[Source 4, Section 6.1]" form.
CITATION_PATTERN = re.compile(r"\[Source\s*\d+[^\]]*\]")


@dataclass
class ValidationResult:
    grounded: bool
    confidence: str  # high | medium | low | not_found
    warning: str | None


def _extract_numbers(text: str) -> List[str]:
    return [m.strip() for m in NUMBER_PATTERN.findall(text) if any(ch.isdigit() for ch in m)]


def validate(
    answer: str,
    retrieved: List[Tuple[Chunk, float]],
) -> ValidationResult:
    if not retrieved:
        return ValidationResult(
            grounded=False,
            confidence="not_found",
            warning="No relevant policy content was found for this question.",
        )

    context_text = " ".join(chunk.text for chunk, _ in retrieved)
    context_numbers = set(_extract_numbers(context_text))

    answer_without_citations = CITATION_PATTERN.sub("", answer)
    answer_numbers = set(_extract_numbers(answer_without_citations))
    unsupported_numbers = {
        n for n in answer_numbers
        if n not in context_numbers and n.rstrip("%") not in context_numbers
    }

    has_citation = bool(CITATION_PATTERN.search(answer))
    top_score = max(score for _, score in retrieved)

    warning = None
    grounded = True
    confidence = "high"

    if top_score < settings.min_relevance_score + 0.1:
        confidence = "medium"

    if not has_citation and "[LLM not configured" not in answer:
        confidence = "low"
        warning = (
            "The answer did not include source citations. Treat the figures below "
            "as unverified and cross-check against the source document."
        )

    if unsupported_numbers:
        grounded = False
        confidence = "low"
        nums = ", ".join(sorted(unsupported_numbers)[:5])
        warning = (
            f"The answer mentions figures ({nums}) that could not be matched to the "
            "retrieved policy text. Please verify these directly with the source "
            "document before relying on them."
        )

    return ValidationResult(grounded=grounded, confidence=confidence, warning=warning)