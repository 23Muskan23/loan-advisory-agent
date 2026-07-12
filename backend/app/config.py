import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Settings:
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    groq_model: str = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

    top_k: int = int(os.getenv("TOP_K", "4"))
    min_relevance_score: float = float(os.getenv("MIN_RELEVANCE_SCORE", "0.30"))
    allowed_origin: str = os.getenv("ALLOWED_ORIGIN", "*")

    raw_docs_dir: str = os.path.join(BASE_DIR, "data", "raw_docs")
    vectorstore_dir: str = os.path.join(BASE_DIR, "data", "vectorstore")
    index_path: str = os.path.join(vectorstore_dir, "faiss.index")
    meta_path: str = os.path.join(vectorstore_dir, "chunks_meta.json")

    chunk_size: int = 800          # characters per chunk
    chunk_overlap: int = 150       # character overlap between chunks


settings = Settings()
os.makedirs(settings.vectorstore_dir, exist_ok=True)
os.makedirs(settings.raw_docs_dir, exist_ok=True)
