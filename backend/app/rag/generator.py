"""
Generates a grounded answer using retrieved chunks as the ONLY source of truth.
Uses Groq's free-tier API (OpenAI-compatible). Only the user's question and the
small set of retrieved chunks are sent to the LLM - never the full documents or
any other user data - to minimize data exposure.
"""

from typing import List, Tuple

from groq import Groq

from app.config import settings
from app.rag.document_processor import Chunk

SYSTEM_PROMPT = """You are Nova Bank's Loan Advisory Assistant.

STRICT RULES:
1. Answer ONLY using the information given in the "CONTEXT" section below. Do not use
   any outside knowledge about loans, interest rates, or banking in general.
2. If the context does not contain enough information to answer the question, say so
   explicitly and do NOT guess or fill in plausible-sounding numbers.
3. Every factual claim (numbers, eligibility rules, fees, percentages) must be traceable
   to the context. When you state a fact, add a bracketed citation like [Source 1],
   [Source 2] referring to the numbered context blocks below.
4. Keep the answer concise, clear, and structured (use short paragraphs or bullet points).
5. Do not provide legal, tax, or investment advice beyond what is stated in the context.
6. Never invent policy numbers, interest rates, or eligibility thresholds.
"""

USER_PROMPT_TEMPLATE = """CONTEXT:
{context_block}

QUESTION:
{question}

Answer the question using ONLY the context above, with bracketed [Source N] citations
for every factual claim. If the context is insufficient, clearly state what is missing.
"""


def _build_context_block(chunks: List[Tuple[Chunk, float]]) -> str:
    blocks = []
    for i, (chunk, score) in enumerate(chunks, start=1):
        blocks.append(
            f"[Source {i}] (Document: {chunk.document} | Section: {chunk.section})\n{chunk.text}"
        )
    return "\n\n".join(blocks)


def generate_answer(question: str, retrieved: List[Tuple[Chunk, float]]) -> str:
    if not retrieved:
        return (
            "I couldn't find anything in the loan policy documents that answers this "
            "question. Please rephrase, or ask about eligibility, interest rates, EMIs, "
            "fees, or documentation for personal, home, or auto loans."
        )

    if not settings.groq_api_key:
        # Fallback: no LLM key configured, return a simple extractive answer instead
        # of failing the demo outright.
        top_chunk, _ = retrieved[0]
        return (
            "[LLM not configured - showing best-matching policy excerpt instead]\n\n"
            f"From {top_chunk.document} ({top_chunk.section}):\n{top_chunk.text}"
        )

    client = Groq(api_key=settings.groq_api_key)
    context_block = _build_context_block(retrieved)
    user_prompt = USER_PROMPT_TEMPLATE.format(context_block=context_block, question=question)

    completion = client.chat.completions.create(
        model=settings.groq_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.1,
        max_tokens=700,
    )
    return completion.choices[0].message.content.strip()
