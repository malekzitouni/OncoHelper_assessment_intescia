"""Shared paths and embedding model configuration."""
from pathlib import Path

from sentence_transformers import SentenceTransformer

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_DATA_FILE = DATA_DIR / "sample_oncology_qa.csv"
LEGACY_DATA_FILE = DATA_DIR / "data_oncology.xlsx"
VECTOR_STORE_DIR = PROJECT_ROOT / "chroma_db_oncology"

# Kept consistent with the original project to avoid changing retrieval behaviour.
bi_encoder = SentenceTransformer("all-MiniLM-L6-v2")
