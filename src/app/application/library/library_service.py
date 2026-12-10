from datetime import datetime, timezone

from loguru import logger

from app.domain.interfaces import ILibraryRepository, IMovieRepository, IProfileRepository

# A partir deste percentual o filme e considerado assistido
FINISHED_RATIO = 0.95


class ProfileNotFoundError(Exception):
    pass


class ProfileForbiddenError(Exception):
    pass


class LibraryService:
    """Continuar assistindo e Minha lista, por perfil."""

    def __init__(self, library_repo: ILibraryRepository, movies_repo: IMovieRepository, profiles_repo: IProfileRepository):
        self.library_repo = library_repo
        self.movies_repo = movies_repo
        self.profiles_repo = profiles_repo

    async def ensure_profile_owner(self, profile_id: str, account_id: str) -> dict:
        profile = await self.profiles_repo.get_profile(profile_id)
        if not profile:
            raise ProfileNotFoundError(profile_id)
        if profile.get("account_id") != account_id:
            logger.warning(f"Conta {account_id} tentou acessar o perfil {profile_id} de outra conta")
            raise ProfileForbiddenError(profile_id)
        return profile

    # ---------- Continuar assistindo ----------

    async def save_progress(self, account_id: str, profile_id: str, movie_id: str, position: float, duration: float) -> dict:
        await self.ensure_profile_owner(profile_id, account_id)
        finished = duration > 0 and position / duration >= FINISHED_RATIO

        if finished:
            await self.library_repo.delete_progress(profile_id, movie_id)
            logger.info(f"Perfil {profile_id} terminou o filme {movie_id}")
        else:
            await self.library_repo.save_progress(profile_id, movie_id, {
                "movie_id": movie_id,
                "position_seconds": position,
                "duration_seconds": duration,
                "updated_at": datetime.now(timezone.utc),
            })

        return {
            "movie_id": movie_id,
            "finished": finished,
            "position_seconds": position,
            "duration_seconds": duration,
        }

    async def delete_progress(self, account_id: str, profile_id: str, movie_id: str):
        await self.ensure_profile_owner(profile_id, account_id)
        await self.library_repo.delete_progress(profile_id, movie_id)

    async def continue_watching(self, account_id: str, profile_id: str, limit: int = 20) -> list:
        await self.ensure_profile_owner(profile_id, account_id)
        items = await self.library_repo.list_progress(profile_id, limit)
        movies = await self.movies_repo.get_by_ids([item["movie_id"] for item in items])

        result = []
        for item in items:
            movie = movies.get(item["movie_id"])
            if movie is None:
                # Filme removido do catalogo
                continue
            result.append({
                **movie,
                "position_seconds": item.get("position_seconds", 0),
                "duration_seconds": item.get("duration_seconds", 0),
            })
        return result

    # ---------- Minha lista ----------

    async def add_favorite(self, account_id: str, profile_id: str, movie_id: str) -> dict:
        await self.ensure_profile_owner(profile_id, account_id)
        await self.library_repo.add_favorite(profile_id, movie_id, {
            "movie_id": movie_id,
            "created_at": datetime.now(timezone.utc),
        })
        return {"movie_id": movie_id, "is_favorite": True}

    async def remove_favorite(self, account_id: str, profile_id: str, movie_id: str) -> dict:
        await self.ensure_profile_owner(profile_id, account_id)
        await self.library_repo.remove_favorite(profile_id, movie_id)
        return {"movie_id": movie_id, "is_favorite": False}

    async def favorites(self, account_id: str, profile_id: str, limit: int = 50) -> list:
        await self.ensure_profile_owner(profile_id, account_id)
        items = await self.library_repo.list_favorites(profile_id, limit)
        movies = await self.movies_repo.get_by_ids([item["movie_id"] for item in items])
        return [movies[item["movie_id"]] for item in items if item["movie_id"] in movies]

    # ---------- Status de um filme ----------

    async def movie_status(self, account_id: str, profile_id: str, movie_id: str) -> dict:
        await self.ensure_profile_owner(profile_id, account_id)
        progress = await self.library_repo.get_progress(profile_id, movie_id)
        return {
            "movie_id": movie_id,
            "is_favorite": await self.library_repo.is_favorite(profile_id, movie_id),
            "position_seconds": progress.get("position_seconds") if progress else None,
            "duration_seconds": progress.get("duration_seconds") if progress else None,
        }
