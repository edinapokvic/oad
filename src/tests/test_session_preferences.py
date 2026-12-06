from fastapi.testclient import TestClient
from langchain_core.documents import Document

from src.agents import nodes
from src.ui.app import app


def test_chat_remembers_genre_exclusions_per_session(monkeypatch):
    class Catalog:
        def similarity_search(self, query, k):
            return [
                Document(page_content=title, metadata={
                    "movie_id": movie_id, "title": title, "genres": genres,
                })
                for movie_id, title, genres in [
                    ("1", "Scary Comedy", "Comedy, Horror"),
                    ("2", "Suspense Comedy", "Comedy, Thriller"),
                    ("3", "Light Comedy", "Comedy"),
                    ("4", "Scary Drama", "Drama, Horror"),
                    ("5", "Quiet Drama", "Drama"),
                ]
            ]

    monkeypatch.setattr(nodes, "get_vectordb", Catalog)
    monkeypatch.setattr(nodes, "USE_MOCK", True)

    with TestClient(app) as client:
        def send(thread_id, message):
            response = client.post(f"/api/v1/chat/{thread_id}", json={"message": message})
            assert response.status_code == 200
            return response.json()

        assert send("first", "No horror or thriller")["mode"] == "clarify"

        comedy = send("first", "Comedy")["content"]
        assert [item["item_id"] for item in comedy["recommendations"]] == ["3"]

        drama = send("first", "Drama instead")["content"]
        assert [item["item_id"] for item in drama["recommendations"]] == ["5"]

        other_session = send("second", "Comedy")["content"]
        assert {item["item_id"] for item in other_session["recommendations"]} == {"1", "2", "3"}
