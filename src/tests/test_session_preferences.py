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


def test_chat_accumulates_excluded_movie_titles_across_action_requests(monkeypatch):
    class Catalog:
        def similarity_search(self, query, k):
            titles = [
                "Tracers (2015)", "Heat (1995)", "Fast and Furious (2009)",
                "Speed (1994)", "Ip Man 2 (2010)",
                *(f"Action Movie {i}" for i in range(1, 23)),
            ]
            return [
                Document(page_content=title, metadata={
                    "movie_id": str(i), "title": title, "genres": "Action",
                })
                for i, title in enumerate(titles)
            ]

    rank_movies = nodes._mock_recommendations
    monkeypatch.setattr(nodes, "get_vectordb", Catalog)
    monkeypatch.setattr(nodes, "USE_MOCK", True)
    monkeypatch.setattr(
        nodes, "_mock_recommendations",
        lambda items, preferences, top_n: rank_movies(items, preferences, top_n=27),
    )

    with TestClient(app) as client:
        def recommend(thread_id, message, count=10):
            response = client.post(f"/api/v1/chat/{thread_id}", json={"message": message})
            assert response.status_code == 200
            payload = response.json()
            assert payload["mode"] == "recommend"
            items = payload["content"]["recommendations"]
            assert len(items) == count
            return {item["title"] for item in items}

        assert {"Tracers (2015)", "Ip Man 2 (2010)"} <= recommend("first", "action")
        assert "Tracers (2015)" not in recommend("first", "5 action without Tracers (2015)", count=5)
        excluded = {"Tracers (2015)", "Ip Man 2 (2010)"}
        assert excluded.isdisjoint(recommend("first", "exclude also Ip Man 2 (action)"))

        excluded.add("Heat (1995)")
        assert excluded.isdisjoint(recommend("first", "Heat bitte ausschließen"))

        excluded.update({"Fast and Furious (2009)", "Speed (1994)"})
        assert excluded.isdisjoint(recommend("first", "also exclude Fast and Furious and Speed"))
        assert excluded.isdisjoint(recommend("first", "please give me 10 action"))

        state = app.state.agent.get_state({"configurable": {"thread_id": "first"}})
        assert state.values["user_preferences"]["excluded_movie_ids"] == ["0", "1", "2", "3", "4"]
        assert "Tracers (2015)" in recommend("second", "10 action recommendations")
