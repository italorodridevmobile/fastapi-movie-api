import asyncio

from app.core.firebase import get_db
from app.domain.interfaces import ILibraryRepository


class FirestoreLibraryRepository(ILibraryRepository):
    """
    profiles/{profile_id}/progress/{movie_id}
    profiles/{profile_id}/favorites/{movie_id}
    """

    def __init__(self):
        self.db = get_db()
        self.profiles = self.db.collection("profiles")

    def _progress(self, profile_id: str):
        return self.profiles.document(profile_id).collection("progress")

    def _favorites(self, profile_id: str):
        return self.profiles.document(profile_id).collection("favorites")

    async def _run(self, fn, *args):
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, fn, *args)

    # ---------- Progresso ----------

    async def get_progress(self, profile_id: str, movie_id: str):
        return await self._run(self._get_progress_sync, profile_id, movie_id)

    def _get_progress_sync(self, profile_id: str, movie_id: str):
        doc = self._progress(profile_id).document(movie_id).get()
        return doc.to_dict() if doc.exists else None

    async def save_progress(self, profile_id: str, movie_id: str, data: dict):
        return await self._run(lambda: self._progress(profile_id).document(movie_id).set(data))

    async def delete_progress(self, profile_id: str, movie_id: str):
        return await self._run(lambda: self._progress(profile_id).document(movie_id).delete())

    async def list_progress(self, profile_id: str, limit: int) -> list:
        return await self._run(self._list_sync, self._progress(profile_id), "updated_at", limit)

    # ---------- Favoritos ----------

    async def is_favorite(self, profile_id: str, movie_id: str) -> bool:
        return await self._run(lambda: self._favorites(profile_id).document(movie_id).get().exists)

    async def add_favorite(self, profile_id: str, movie_id: str, data: dict):
        return await self._run(lambda: self._favorites(profile_id).document(movie_id).set(data))

    async def remove_favorite(self, profile_id: str, movie_id: str):
        return await self._run(lambda: self._favorites(profile_id).document(movie_id).delete())

    async def list_favorites(self, profile_id: str, limit: int) -> list:
        return await self._run(self._list_sync, self._favorites(profile_id), "created_at", limit)

    @staticmethod
    def _list_sync(collection, order_field: str, limit: int) -> list:
        query = collection.order_by(order_field, direction="DESCENDING").limit(limit)
        return [{"movie_id": doc.id, **doc.to_dict()} for doc in query.stream()]
