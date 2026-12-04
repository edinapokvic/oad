"""
Dataset ingestion, Document conversion, and Chroma vector database indexing.
"""

import csv
from pathlib import Path
import re
from typing import Optional

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from src.utils import config


MOVIE_COLLECTION = "movielens"
INDEX_BATCH_SIZE = 128


def get_embeddings() -> OpenAIEmbeddings:
    """
    Initializes and returns the OpenAI / LLMDuckt embedding model.
    """
    kwargs = {"model": config.EMBEDDING_MODEL_NAME}
    if config.LLMDUCKT_API_KEY:
        kwargs["api_key"] = config.LLMDUCKT_API_KEY
    if config.LLMDUCKT_BASE_URL:
        kwargs["base_url"] = config.LLMDUCKT_BASE_URL
    return OpenAIEmbeddings(**kwargs)


def index_dataset(raw_file_path: Optional[str] = None) -> Chroma:
    """Upsert one searchable document per movie from a MovieLens CSV."""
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
                vectorstore.add_documents(batch)
                batch.clear()

        if batch:
            vectorstore.add_documents(batch)
    return vectorstore


if __name__ == "__main__":
    print("Running dataset indexing...")
    index_dataset()
    print("Indexing completed.")
