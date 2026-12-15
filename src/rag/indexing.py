"""
Dataset ingestion, Document conversion, and Chroma vector database indexing.
"""

import csv
from pathlib import Path
import re
from time import sleep
from typing import Optional


from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from openai import RateLimitError
from src.utils import config
from functools import lru_cache

from langchain_huggingface import HuggingFaceEmbeddings


MOVIE_COLLECTION = "movielens"
INDEX_BATCH_SIZE = 128
MAX_RATE_LIMIT_RETRIES = 5

def get_embeddings() -> HuggingFaceEmbeddings:
    """Load the local embedding model shared by indexing and retrieval."""
    return HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")


class _CachedQueryEmbeddings(Embeddings):
    """Reuse query vectors without caching catalog results."""

    def __init__(self, embeddings: Embeddings):
        self._embeddings = embeddings
        self._embed_query = lru_cache(maxsize=256)(embeddings.embed_query)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._embeddings.embed_documents(texts)

    def embed_query(self, text: str) -> list[float]:
        return self._embed_query(text).copy()


@lru_cache(maxsize=1)
def get_vectordb() -> Chroma:
    """
    Loads the already-persisted Chroma collection. Does NOT re-index —
    index_dataset() must have been run beforehand to populate PERSIST_DIR.
    """
    return Chroma(
        collection_name=MOVIE_COLLECTION,
        persist_directory=str(config.VECTOR_STORE_PATH),
        embedding_function=_CachedQueryEmbeddings(get_embeddings()),
    )

def _index_batch(vectorstore: Chroma, batch: list[Document]) -> None:
    stored = vectorstore.get(ids=[doc.id for doc in batch], include=["documents"])
    existing = dict(zip(stored["ids"], stored["documents"]))
    pending = [doc for doc in batch if existing.get(doc.id) != doc.page_content]
    if not pending:
        return

    for attempt in range(MAX_RATE_LIMIT_RETRIES + 1):
        try:
            vectorstore.add_documents(pending)
            return
        except RateLimitError as error:
            if attempt == MAX_RATE_LIMIT_RETRIES or error.code == "insufficient_quota":
                raise
            headers = error.response.headers
            seconds = headers.get("retry-after")
            milliseconds = headers.get("retry-after-ms") or headers.get("x-ms-retry-after-ms")
            hint = re.search(r"retry after (\d+) seconds?", error.message, re.IGNORECASE)
            if milliseconds and milliseconds.isdecimal():
                delay = int(milliseconds) / 1000
            elif seconds and seconds.isdecimal():
                delay = int(seconds)
            elif hint:
                delay = int(hint.group(1))
            else:
                delay = 60 * (2 ** attempt)
            print(f"Embedding rate limit reached. Retrying in {delay + 1:g}s.", flush=True)
            sleep(delay + 1)


def index_dataset(raw_file_path: Optional[str] = None) -> Chroma:
    """Create or update the persistent MovieLens catalog from a CSV."""
    path = Path(raw_file_path) if raw_file_path else config.RAW_DATA_PATH / "movies.csv"
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        if not {"movieId", "title", "genres"}.issubset(rows.fieldnames or []):
            raise ValueError(f"{path} must contain movieId, title, and genres columns")

        vectorstore = Chroma(
            collection_name=MOVIE_COLLECTION,
            persist_directory=str(config.VECTOR_STORE_PATH),
            embedding_function=get_embeddings(),
        )
        batch = []
        for row in rows:
            movie_id = int(row["movieId"])
            title = row["title"].strip()
            genres = row["genres"].replace("|", ", ")
            metadata = {"movie_id": movie_id, "title": title, "genres": genres}
            year = re.search(r" \((\d{4})\)$", title)
            if year:
                metadata["year"] = int(year.group(1))

            batch.append(Document(
                id=str(movie_id),
                page_content=f"Title: {title}\nGenres: {genres}",
                metadata=metadata,
            ))
            if len(batch) == INDEX_BATCH_SIZE:
                _index_batch(vectorstore, batch)
                batch.clear()

        if batch:
            _index_batch(vectorstore, batch)
    return vectorstore


if __name__ == "__main__":
    print("Running dataset indexing...")
    index_dataset()
    print("Indexing completed.")
