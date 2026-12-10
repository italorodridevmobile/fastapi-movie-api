"""Testes HTTP das rotas novas, sem Firebase (dependencias substituidas)."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from fastapi.testclient import TestClient

from main import app
from app.api.auth.auth import get_current_user
from app.api.routes.library_routes import get_library_service
from app.api.routes.movies_routes import get_movie_service
from app.application.library.library_service import LibraryService


@pytest.fixture
def repos():
    library_repo, movies_repo, profiles_repo = MagicMock(), MagicMock(), MagicMock()
    profiles_repo.get_profile = AsyncMock(return_value={"id": "p1", "account_id": "uid-1"})
    return library_repo, movies_repo, profiles_repo


@pytest.fixture
def client(repos):
    library_repo, movies_repo, profiles_repo = repos
    movie_service = MagicMock()
    movie_service.get_movie = AsyncMock(side_effect=lambda movie_id: {"id": "m1", "title": "Filme"} if movie_id == "m1" else None)

    app.dependency_overrides[get_current_user] = lambda: {"uid": "uid-1"}
    app.dependency_overrides[get_library_service] = lambda: LibraryService(library_repo, movies_repo, profiles_repo)
    app.dependency_overrides[get_movie_service] = lambda: movie_service
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_movie_detail(client):
    assert client.get("/api/v1/movies/detail/m1").json()["title"] == "Filme"
    assert client.get("/api/v1/movies/detail/nao-existe").status_code == 404


def test_save_progress(client, repos):
    library_repo = repos[0]
    library_repo.save_progress = AsyncMock()

    res = client.put("/api/v1/library/p1/progress/m1", json={"position_seconds": 120, "duration_seconds": 3600})

    assert res.status_code == 200
    assert res.json()["finished"] is False
    library_repo.save_progress.assert_called_once()


def test_progress_validation(client):
    res = client.put("/api/v1/library/p1/progress/m1", json={"position_seconds": -1, "duration_seconds": 10})
    assert res.status_code == 422


def test_other_account_gets_403(client, repos):
    repos[2].get_profile = AsyncMock(return_value={"id": "p1", "account_id": "outra-conta"})
    assert client.get("/api/v1/library/p1/favorites").status_code == 403


def test_missing_profile_gets_404(client, repos):
    repos[2].get_profile = AsyncMock(return_value=None)
    assert client.get("/api/v1/library/p1/continue-watching").status_code == 404


def test_favorite_toggle_and_status(client, repos):
    library_repo = repos[0]
    library_repo.add_favorite = AsyncMock()
    library_repo.remove_favorite = AsyncMock()
    library_repo.get_progress = AsyncMock(return_value=None)
    library_repo.is_favorite = AsyncMock(return_value=True)

    assert client.put("/api/v1/library/p1/favorites/m1").json() == {"movie_id": "m1", "is_favorite": True}
    assert client.delete("/api/v1/library/p1/favorites/m1").json()["is_favorite"] is False
    status = client.get("/api/v1/library/p1/status/m1").json()
    assert status["is_favorite"] is True and status["position_seconds"] is None


def test_continue_watching_returns_movies_with_position(client, repos):
    library_repo, movies_repo, _ = repos
    library_repo.list_progress = AsyncMock(return_value=[{"movie_id": "m1", "position_seconds": 30, "duration_seconds": 60}])
    movies_repo.get_by_ids = AsyncMock(return_value={"m1": {"id": "m1", "title": "Filme"}})

    body = client.get("/api/v1/library/p1/continue-watching?limit=5").json()

    assert body == [{"id": "m1", "title": "Filme", "position_seconds": 30, "duration_seconds": 60}]
