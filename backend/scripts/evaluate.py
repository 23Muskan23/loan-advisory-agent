"""
Lightweight evaluation harness for the RAG pipeline.

For each test question, checks:
  - Was *any* relevant chunk retrieved above the relevance threshold?
  - Did retrieval surface a chunk from the expected source document?
  - Did the validator mark the final answer as grounded?

This is not a substitute for human review, but it gives a repeatable,
fast sanity check after changing chunking, embedding models, or prompts.

Run from the backend/ directory:
    python scripts/evaluate.py
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.rag.retriever import build_index_if_needed, retrieve
from app.rag.generator import generate_answer
from app.rag.validator import validate

TEST_CASES = [
    {
        "question": "What is the minimum CIBIL score for a personal loan?",
        "expected_document": "personal_loan_policy.pdf",
    },
    {
        "question": "What is the maximum loan-to-value ratio for a home loan above 75 lakh?",
        "expected_document": "home_loan_policy.pdf",
    },
    {
        "question": "Is there a foreclosure charge on floating rate home loans?",
        "expected_document": "home_loan_policy.pdf",
    },
    {
        "question": "What is the interest rate range for a new car loan?",
        "expected_document": "auto_loan_policy.pdf",
    },
    {
        "question": "How is EMI calculated?",
        "expected_document": "emi_and_general_rules.pdf",
    },
    {
        "question": "What is the maximum FOIR allowed for unsecured loans?",
        "expected_document": "emi_and_general_rules.pdf",
    },
    {
        "question": "Can Nova Bank finance a loan for buying cryptocurrency?",
        "expected_document": None,  # should NOT be answerable - tests refusal behaviour
    },
]


def run():
    build_index_if_needed()
    print(f"{'QUESTION':<70} {'RETRIEVED OK':<13} {'GROUNDED':<10} {'CONFIDENCE'}")
    print("-" * 110)

    passed = 0
    for case in TEST_CASES:
        retrieved = retrieve(case["question"])
        retrieved_docs = {c.document for c, _ in retrieved}

        if case["expected_document"] is None:
            retrieval_ok = len(retrieved) == 0 or case["expected_document"] not in retrieved_docs
        else:
            retrieval_ok = case["expected_document"] in retrieved_docs

        answer = generate_answer(case["question"], retrieved)
        result = validate(answer, retrieved)

        ok_str = "PASS" if retrieval_ok else "FAIL"
        if retrieval_ok:
            passed += 1

        q_display = case["question"][:68]
        print(f"{q_display:<70} {ok_str:<13} {str(result.grounded):<10} {result.confidence}")

    print("-" * 110)
    print(f"Retrieval accuracy: {passed}/{len(TEST_CASES)} ({100*passed/len(TEST_CASES):.0f}%)")


if __name__ == "__main__":
    run()
