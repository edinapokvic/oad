"""
Catalog vector retriever interface for grounded item search.
"""

from langchain_chroma import Chroma
from src.utils import config
from src.rag.indexing import MOVIE_COLLECTION, get_embeddings


def get_retriever(k: int = 5):
    """Load the MovieLens catalog and return a similarity retriever."""
    embeddings = get_embeddings()
    vectorstore = Chroma(
        collection_name=MOVIE_COLLECTION,
        persist_directory=str(config.VECTOR_STORE_PATH),
        embedding_function=embeddings,
        create_collection_if_not_exists=False,
    )
    return vectorstore.as_retriever(search_kwargs={"k": k})
