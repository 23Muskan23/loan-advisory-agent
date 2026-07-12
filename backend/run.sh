#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv .venv
fi

source .venv/bin/activate
pip install -q --upgrade pip
pip install -q -r requirements.txt

if [ ! -f ".env" ]; then
  cp .env.example .env
  echo "Created .env from .env.example — add your free GROQ_API_KEY before chatting."
fi

if [ ! -f "data/raw_docs/personal_loan_policy.pdf" ]; then
  echo "Generating synthetic policy documents..."
  python scripts/generate_synthetic_docs.py
fi

echo "Starting API on http://localhost:8000 (docs at /docs)..."
uvicorn app.main:app --reload --port 8000
