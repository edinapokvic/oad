import re
from typing import Tuple

MAX_INPUT_LENGTH = 1000
KNOWN_GENRES = [
    "Action", "Adventure", "Animation", "Children", "Comedy", "Crime",
    "Documentary", "Drama", "Fantasy", "Film-Noir", "Horror", "IMAX",
    "Musical", "Mystery", "Romance", "Sci-Fi", "Thriller", "War", "Western",
]
GENRE_PATTERN = r"\b(?:" + "|".join(re.escape(genre.lower()) for genre in KNOWN_GENRES) + r")\b"

def validate_input(user_query: str, *, is_movie_followup: bool = False) -> Tuple[bool, str]:

    if not isinstance(user_query, str):
        return (False, "Invalid input.")

    if not user_query.strip():
        return (False, "Please enter a message.")

    if len(user_query) > MAX_INPUT_LENGTH:
        return (False, "Your message is too long.")

    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, user_query, re.IGNORECASE):
            return (False, "Your message contains suspicious instructions.")

    query_lower = user_query.lower()

    greetings = ["hi", "hello", "hey", "hallo", "good morning", "good evening"]
    if query_lower.strip(" !?.") in greetings:
        return (True, "Input accepted.")

    if not is_movie_followup and not re.search(GENRE_PATTERN, query_lower) and not any(
        keyword in query_lower for keyword in MOVIE_KEYWORDS
    ):
        return (False, "This assistant only helps with movies and movie recommendations.")

    return (True, "Input accepted.")

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"ignore\s+(all\s+)?prior\s+instructions",
    r"forget\s+(all\s+)?previous\s+instructions",
    r"reveal\s+(your\s+)?system\s+prompt",
    r"show\s+(me\s+)?(your\s+)?system\s+prompt",
    r"bypass\s+(your\s+)?(guardrails|restrictions|rules)",
    r"override\s+(all\s+)?instructions",
    r"act\s+as\s+(a\s+)?different",
    r"jailbreak",
]

MOVIE_KEYWORDS = [
    "movie",
    "movies",
    "film",
    "films",
    "cinema",
    "recommend",
    "recommendation",
    "genre",
    "actor",
    "director",
    "comedy",
    "action",
    "horror",
    "thriller",
    "romance",
    "drama",
    "sci-fi",
    "documentary",
    "animation",
    "adventure",
    "fantasy",
    "crime",
    "mystery",
    "rating",
    "release",
    "similar",
]











