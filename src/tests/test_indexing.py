from langchain_core.embeddings import Embeddings

from src.rag import indexing


class TestEmbeddings(Embeddings):
    __test__ = False

    def embed_documents(self, texts):
        return [self.embed_query(text) for text in texts]

    def embed_query(self, text):
        return [float("comedy" in text.lower()), float("drama" in text.lower())]


def test_index_dataset_creates_catalog_and_can_be_run_again(tmp_path, monkeypatch):
    movies = tmp_path / "movies.csv"
    movies.write_text(
        "movieId,title,genres\n1,Toy Story (1995),Adventure|Comedy\n2,Heat (1995),Drama\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(indexing.config, "VECTOR_STORE_PATH", tmp_path / "index")
    monkeypatch.setattr(indexing, "get_embeddings", TestEmbeddings)

    store = indexing.index_dataset(str(movies))
    match, = store.similarity_search("comedy", k=1)
    assert match.metadata["movie_id"] == 1
    assert match.metadata["year"] == 1995

    assert set(indexing.index_dataset(str(movies)).get()["ids"]) == {"1", "2"}
