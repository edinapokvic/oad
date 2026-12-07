# MovieLens catalog

Download a [MovieLens release](https://grouplens.org/datasets/movielens/) and
extract `movies.csv` to `data/raw/movies.csv`. The smaller release is suitable
for development. The indexer reads the `movieId`, `title`, and `genres` columns.

From the repository root, run `python -m src.rag.indexing`. Chroma stores the
catalog in `data/vectorstore/`. The local embedding model
`sentence-transformers/all-MiniLM-L6-v2` may be downloaded on first use.

Re-running the import updates entries by MovieLens ID and skips unchanged
movies. Movies absent from a later CSV remain in the existing index. When
switching datasets, back up the old index and initialize an empty index
directory. Git ignores the raw data and local vector store.
