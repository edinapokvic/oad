
from typing import Any, List, Tuple


def validate_output(
    response_text: str,
    retrieved_docs: List[Any]
) -> Tuple[bool, str]:
    """
    Validates generated movie recommendations against retrieved
    MovieLens catalog documents.

    Returns:
        (is_valid, sanitized_response)
    """

    # 1. Check response type
    if not isinstance(response_text, str):
        return (False, "Invalid response format.")

    # 2. Check if response is empty
    response = response_text.strip()

    if not response:
        return (False, "Response is empty.")

    # 3. Check if retrieved documents exist
    if not isinstance(retrieved_docs, list) or not retrieved_docs:
        return (False, "No catalog documents were found.")

    # 4. Extract movie titles from retrieved documents
    movie_titles = []

    for doc in retrieved_docs:
        metadata = getattr(doc, "metadata", None)

        if not isinstance(metadata, dict):
            continue

        title = metadata.get("title")

        if isinstance(title, str) and title.strip():
            movie_titles.append(title.strip())

    # 5. Check if documents contain valid movie titles
    if not movie_titles:
        return (False, "No valid movie titles were found in the catalog.")

    # 6. Check if at least one retrieved movie appears in the response
    response_lower = response.casefold()

    found_movies = [
        title for title in movie_titles
        if title.casefold() in response_lower
    ]

    if not found_movies:
        return (
            False,
            "The response does not contain any movies from the retrieved catalog."
        )

    # 7. Return validated response
    return (True, response)
