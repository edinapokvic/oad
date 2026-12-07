# System Description and Design Patterns

## Architecture and request flow

The recommender combines a browser chat, a FastAPI endpoint, a LangGraph workflow, and a persistent Chroma catalog. The browser generates an ID for each chat instance. FastAPI creates the compiled graph once at application startup and passes the ID to LangGraph as the thread_id on every request.

The graph checks the latest message and updates genre preferences and film exclusions. If the genre is unknown, it asks a follow-up question with selectable options. Otherwise, it searches the catalog and filters results by preferred genres, excluded genres, and excluded MovieLens IDs. Model mode creates a structured draft from the filtered results. Mock mode ranks the same results deterministically. The final node validates IDs and uses catalog titles and genres in the published cards.

## Retrieval and data preparation

The importer reads movieId, title, and genres from MovieLens. Each movie row is a single searchable document. A release year in the title is also stored as metadata. The local sentence-transformers/all-MiniLM-L6-v2 model embeds the documents and the search queries. Chroma persists vectors and metadata under data/vectorstore/. Reimporting the same CSV skips unchanged films by ID. Use a fresh index when replacing the catalog with a different dataset. The search retrieves up to 40 candidates before deterministic filtering.

## Design patterns

| Pattern | Application and rationale |
|---|---|
| Stateful single-agent workflow | A graph coordinates validation, clarification, search, and response generation. Conditional routing ends a turn early when input is rejected or clarification is sufficient. |
| Retrieval-augmented generation | The catalog supplies film IDs and genres as evidence. This allows the final node to check every recommended ID against the filtered results. |
| Checkpointing | LangGraph retains message history and structured preferences per thread. In-memory checkpoints meet the active-session requirement without a profile database. |
| Structured draft and validation | A Pydantic schema gives model output a defined shape. The final node checks the returned IDs before sending the same response contract to the API and browser. |

## Limitations and verification

Rules recognize known genres and explicit exclusions. The final node verifies IDs and reuses catalog titles and genres. Individual factual claims in free-form model explanations are not independently verified. MemorySaver keeps state in the server process, so restarting the process starts new sessions.

Automated tests cover importing into an empty Chroma index with test embeddings and multi-turn chat behavior with simulated recommendations. A full demonstration uses the selected MovieLens dataset, the local embedding model, and a configured chat model.
