from __future__ import annotations

import logging
import os
from pathlib import Path

import numpy as np
import pandas as pd
from langchain.schema import Document
from langchain_chroma import Chroma

from src.helpers.constants import (
    DEFAULT_DATA_FILE,
    LEGACY_DATA_FILE,
    VECTOR_STORE_DIR,
    bi_encoder,
)
from src.helpers.document_retriever import SentenceTransformerEmbeddings

logger = logging.getLogger(__name__)


def _remove_duplicates(df: pd.DataFrame, similarity_threshold: float = 0.85) -> pd.DataFrame:
    df = df.drop_duplicates(subset=["Question", "Answer"], keep="first").reset_index(drop=True)
    if len(df) <= 1:
        return df

    embeddings = bi_encoder.encode(df["Question"].astype(str).tolist(), normalize_embeddings=True)
    similarity_matrix = np.dot(embeddings, embeddings.T)
    to_drop = set()
    for i in range(len(df)):
        if i in to_drop:
            continue
        for j in range(i + 1, len(df)):
            if j in to_drop:
                continue
            if similarity_matrix[i, j] > similarity_threshold:
                shorter = i if len(str(df.iloc[i]["Answer"])) < len(str(df.iloc[j]["Answer"])) else j
                to_drop.add(shorter)
    return df.drop(df.index[list(to_drop)]).reset_index(drop=True)


def _resolve_data_file() -> Path:
    configured = os.getenv("ONCOLOGY_DATA_PATH")
    if configured:
        return Path(configured).expanduser().resolve()
    if LEGACY_DATA_FILE.exists():
        return LEGACY_DATA_FILE
    return DEFAULT_DATA_FILE


def _load_dataset(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Knowledge-base data file not found: {path}")
    if path.suffix.lower() == ".csv":
        df = pd.read_csv(path)
    elif path.suffix.lower() in {".xlsx", ".xls"}:
        df = pd.read_excel(path)
    else:
        raise ValueError("ONCOLOGY_DATA_PATH must point to a CSV or Excel file")

    missing = {"Question", "Answer"} - set(df.columns)
    if missing:
        raise ValueError(f"Dataset is missing required columns: {sorted(missing)}")
    return df[["Question", "Answer"]].dropna()


def create_vectorstore() -> Chroma:
    data_file = _resolve_data_file()
    logger.info("Building knowledge base from %s", data_file)
    oncology_data = _remove_duplicates(_load_dataset(data_file))

    embeddings = SentenceTransformerEmbeddings(bi_encoder)
    try:
        import chromadb

        client = chromadb.PersistentClient(path=str(VECTOR_STORE_DIR))
        try:
            client.delete_collection("oncology_qa")
        except Exception:
            pass
    except Exception:
        logger.debug("No existing Chroma collection removed", exc_info=True)

    vector_store = Chroma(
        collection_name="oncology_qa",
        embedding_function=embeddings,
        persist_directory=str(VECTOR_STORE_DIR),
    )
    documents = [
        Document(page_content=f"Question: {row.Question}\nAnswer: {row.Answer}")
        for row in oncology_data.itertuples(index=False)
    ]
    vector_store.add_documents(documents=documents)
    logger.info("Knowledge base created with %d documents", len(documents))
    return vector_store


def main() -> None:
    create_vectorstore()


if __name__ == "__main__":
    main()
