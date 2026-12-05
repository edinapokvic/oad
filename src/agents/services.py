"""
Catalog search and LLM access for the agent nodes.

USE_MOCK=1 (default) uses a tiny local catalog and a fake model, so no
LLMDuckt prompts are spent. Set USE_MOCK=0 in .env for the real services.
"""

import os
from typing import Any, Dict, List

from src.utils import config  # also loads .env

USE_MOCK = os.getenv("USE_MOCK", "1") == "1"

MOCK_CATALOG: List[Dict[str, Any]] = [
    {"item_id": "1", "title": "Toy Story (1995)", "genres": ["Adventure", "Animation", "Children", "Comedy", "Fantasy"]},
    {"item_id": "3", "title": "Grumpier Old Men (1995)", "genres": ["Comedy", "Romance"]},
    {"item_id": "19", "title": "Ace Ventura: When Nature Calls (1995)", "genres": ["Comedy"]},
    {"item_id": "39", "title": "Clueless (1995)", "genres": ["Comedy", "Romance"]},
    {"item_id": "70", "title": "From Dusk Till Dawn (1996)", "genres": ["Action", "Comedy", "Horror", "Thriller"]},
    {"item_id": "588", "title": "Aladdin (1992)", "genres": ["Adventure", "Animation", "Children", "Comedy", "Musical"]},
    {"item_id": "364", "title": "Lion King, The (1994)", "genres": ["Adventure", "Animation", "Children", "Drama", "Musical"]},
    {"item_id": "6", "title": "Heat (1995)", "genres": ["Action", "Crime", "Thriller"]},
    {"item_id": "260", "title": "Star Wars: Episode IV - A New Hope (1977)", "genres": ["Action", "Adventure", "Sci-Fi"]},
    {"item_id": "593", "title": "Silence of the Lambs, The (1991)", "genres": ["Crime", "Horror", "Thriller"]},
]


def _doc_to_item(doc) -> Dict[str, Any]:
    """Converts a retrieved Document to a plain dict.
    ASSUMPTION: metadata keys item_id/title/genres (confirm with the RAG person)."""
    genres = doc.metadata.get("genres", [])
    if isinstance(genres, str):
        genres = [g for g in genres.split("|") if g]
    return {
        "item_id": str(doc.metadata.get("item_id", "")),
        "title": doc.metadata.get("title", ""),
        "genres": genres,
    }


def search_catalog(preferences: Dict[str, Any], k: int = 10) -> List[Dict[str, Any]]:
    """Returns up to k catalog items matching the wanted genres and not the excluded ones."""
    categories = set(preferences.get("categories", []))
    excluded = set(preferences.get("excluded_categories", []))

    if USE_MOCK:
        items = list(MOCK_CATALOG)
    else:
        from src.rag.retriever import get_retriever
        query = "Genres: " + ", ".join(sorted(categories))
        docs = get_retriever(k=50).invoke(query)  # many candidates, filtered below
        items = [_doc_to_item(doc) for doc in docs]

    matches = [
        item for item in items
        if categories & set(item["genres"]) and not excluded & set(item["genres"])
    ]
    return matches[:k]


def get_llm():
    """Real LLMDuckt chat model. Only called when USE_MOCK=0."""
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(
        model=config.LLM_MODEL_NAME,
        api_key=config.LLMDUCKT_API_KEY,
        base_url=config.LLMDUCKT_BASE_URL,
    )