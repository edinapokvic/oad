# OAD 2026 – MovieLens Recommender

A browser chat for discovering films from MovieLens. It asks for a genre when
needed, remembers exclusions for the active chat, and presents recommendations
with catalog details and explanations.

## Setup

1. Create a Python 3.10+ virtual environment and install the dependencies:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   ```

2. Download a MovieLens release and put its `movies.csv` in `data/raw/`.
   See the [catalog instructions](data/README.md).
3. Build the index and start the web app:

   ```bash
   python -m src.rag.indexing
   python -m src.ui.app
   ```

4. Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Try
   `Recommend a movie`, choose `Comedy`, then send `without horror`.

The default mode ranks catalog results without calling an LLM. To use LLMDuckt,
copy `.env.example` to `.env`, set the chat endpoint credentials and model, and
add `USE_MOCK=0`. Catalog embeddings are computed locally in either mode.
The first embedding run may download the model.

Run the tests with `python -m pytest`.

## Project structure

- `src/agents/` contains the LangGraph workflow, state, and recommendation logic.
- `src/guardrails/` contains input and output checks.
- `src/rag/` contains MovieLens indexing and Chroma retrieval.
- `src/ui/` contains the FastAPI endpoints and browser chat.

## Project documentation

- [Anforderungsspezifikation](docs/requirements_specification.md)
- [Konzeptioneller Entwurf und Klassendiagramme](docs/class_diagrams.md)
- [Systembeschreibung und Designmuster](docs/system_description.md)
