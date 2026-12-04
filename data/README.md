## MovieLens catalog

Download MovieLens from [GroupLens](https://grouplens.org/datasets/movielens/) and
extract `movies.csv` to `data/raw/movies.csv`. The small dataset works for development.

Configure the embedding endpoint, model, and API key using `.env.example`.
From the repository root, run `python -m src.rag.indexing` to build the catalog
in `data/vectorstore/`. Search it with
`get_retriever().invoke("animated adventure")` from `src.rag.retriever`.

The index contains one document per movie with a title, genres, MovieLens ID,
and release year when present. Indexing the same file again updates entries by
MovieLens ID. The raw CSV and local vector store are ignored by Git.
