"""
Dataset ingestion, Document conversion, and Chroma vector database indexing.
"""

import csv
from pathlib import Path
import re
from time import sleep
from typing import Optional
import chromadb


from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from openai import RateLimitError
from src.utils import config
from functools import lru_cache

from langchain_huggingface import HuggingFaceEmbeddings


MOVIE_COLLECTION = "movielens"
INDEX_BATCH_SIZE = 128
MAX_RATE_LIMIT_RETRIES = 5

def get_embeddings() -> OpenAIEmbeddings:
    """
    Initializes and returns the OpenAI / LLMDuckt embedding model.
    """

    # this is just temporary to avoid using LLMDUCKT. TODO: remove
    embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
    return embeddings

    kwargs = {"model": config.EMBEDDING_MODEL_NAME}
    if config.LLMDUCKT_API_KEY:
        kwargs["api_key"] = config.LLMDUCKT_API_KEY
    if config.LLMDUCKT_BASE_URL:
        kwargs["base_url"] = config.LLMDUCKT_BASE_URL
    return OpenAIEmbeddings(**kwargs)

@lru_cache(maxsize=1)
def get_vectordb() -> Chroma:
    """
    Loads the already-persisted Chroma collection. Does NOT re-index —
    index_dataset() must have been run beforehand to populate PERSIST_DIR.
    """
    return Chroma(
        collection_name=MOVIE_COLLECTION,
        persist_directory=str(config.VECTOR_STORE_PATH),
        embedding_function=get_embeddings(),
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
    """
    Loads raw dataset, converts items into Documents, creates embeddings,
    and persists them into the vector database.
    
    TODO: Implement dataset parsing, text chunking/formatting, and vector indexing.
    """
    # 1. Load domain data (e.g., MovieLens, Recipes, or Amazon Reviews) and optional additional data.
    # 2. Convert records into LangChain Document objects with page_content and metadata
    # 3. Create and persist Chroma vector store

    client = chromadb.PersistentClient(path=str(config.VECTOR_STORE_PATH))
    client.delete_collection(MOVIE_COLLECTION)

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
