import pytest
from unittest.mock import AsyncMock, MagicMock

from app.application.library.library_service import (
    LibraryService,
    ProfileForbiddenError,
    ProfileNotFoundError,
)


@pytest.fixture
def library_repo():
    return MagicMock()


@pytest.fixture
def movies_repo():
    return MagicMock()


@pytest.fixture
def profiles_repo():
    repo = MagicMock()
    repo.get_profile = AsyncMock(return_value={"id": "p1", "account_id": "uid-1"})
    return repo


@pytest.fixture
def service(library_repo, movies_repo, profiles_repo):
    return LibraryService(library_repo, movies_repo, profiles_repo)


@pytest.mark.asyncio
async def test_rejects_profile_from_other_account(service, library_repo):
    library_repo.save_progress = AsyncMock()

    with pytest.raises(ProfileForbiddenError):
        await service.save_progress("outra-conta", "p1", "m1", 10, 100)

    library_repo.save_progress.assert_not_called()


@pytest.mark.asyncio
async def test_rejects_missing_profile(service, profiles_repo):
    profiles_repo.get_profile = AsyncMock(return_value=None)

    with pytest.raises(ProfileNotFoundError):
        await service.favorites("uid-1", "nao-existe")


@pytest.mark.asyncio
async def test_save_progress_in_the_middle(service, library_repo):
    library_repo.save_progress = AsyncMock()
    library_repo.delete_progress = AsyncMock()

    result = await service.save_progress("uid-1", "p1", "m1", 600, 7200)

    assert result["finished"] is False
    args, _ = library_repo.save_progress.call_args
    assert args[0] == "p1" and args[1] == "m1"
    assert args[2]["position_seconds"] == 600
    assert "updated_at" in args[2]
    library_repo.delete_progress.assert_not_called()


@pytest.mark.asyncio
async def test_save_progress_near_the_end_removes_item(service, library_repo):
    library_repo.save_progress = AsyncMock()
    library_repo.delete_progress = AsyncMock()

    result = await service.save_progress("uid-1", "p1", "m1", 96, 100)

    assert result["finished"] is True
    library_repo.delete_progress.assert_called_once_with("p1", "m1")
    library_repo.save_progress.assert_not_called()


@pytest.mark.asyncio
async def test_continue_watching_keeps_order_and_skips_deleted_movies(service, library_repo, movies_repo):
    library_repo.list_progress = AsyncMock(return_value=[
        {"movie_id": "m2", "position_seconds": 50, "duration_seconds": 100},
        {"movie_id": "apagado", "position_seconds": 10, "duration_seconds": 100},
        {"movie_id": "m1", "position_seconds": 20, "duration_seconds": 100},
    ])
    movies_repo.get_by_ids = AsyncMock(return_value={
        "m1": {"id": "m1", "title": "Filme 1"},
        "m2": {"id": "m2", "title": "Filme 2"},
    })

    result = await service.continue_watching("uid-1", "p1", limit=10)

    assert [m["id"] for m in result] == ["m2", "m1"]
    assert result[0]["position_seconds"] == 50
    library_repo.list_progress.assert_called_once_with("p1", 10)


@pytest.mark.asyncio
async def test_favorites_add_list_remove(service, library_repo, movies_repo):
    library_repo.add_favorite = AsyncMock()
    library_repo.remove_favorite = AsyncMock()
    library_repo.list_favorites = AsyncMock(return_value=[{"movie_id": "m1"}, {"movie_id": "apagado"}])
    movies_repo.get_by_ids = AsyncMock(return_value={"m1": {"id": "m1", "title": "Filme 1"}})

    added = await service.add_favorite("uid-1", "p1", "m1")
    listed = await service.favorites("uid-1", "p1")
    removed = await service.remove_favorite("uid-1", "p1", "m1")

    assert added == {"movie_id": "m1", "is_favorite": True}
    assert listed == [{"id": "m1", "title": "Filme 1"}]
    assert removed == {"movie_id": "m1", "is_favorite": False}
    library_repo.remove_favorite.assert_called_once_with("p1", "m1")


@pytest.mark.asyncio
async def test_movie_status(service, library_repo):
    library_repo.get_progress = AsyncMock(return_value={"position_seconds": 300, "duration_seconds": 3600})
    library_repo.is_favorite = AsyncMock(return_value=True)

    result = await service.movie_status("uid-1", "p1", "m1")

    assert result == {"movie_id": "m1", "is_favorite": True, "position_seconds": 300, "duration_seconds": 3600}


@pytest.mark.asyncio
async def test_movie_status_without_progress(service, library_repo):
    library_repo.get_progress = AsyncMock(return_value=None)
    library_repo.is_favorite = AsyncMock(return_value=False)

    result = await service.movie_status("uid-1", "p1", "m1")

    assert result["position_seconds"] is None
    assert result["is_favorite"] is False
