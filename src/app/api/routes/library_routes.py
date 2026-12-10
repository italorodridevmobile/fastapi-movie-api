from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.auth.auth import get_current_user
from app.api.schemas.library_schemas import (
    FavoriteResponse,
    MovieStatusResponse,
    ProgressResponse,
    ProgressUpdate,
)
from app.application.library.library_service import (
    LibraryService,
    ProfileForbiddenError,
    ProfileNotFoundError,
)
from app.infrastructure.library_firestore_repo import FirestoreLibraryRepository
from app.infrastructure.movies_firestore_repo import FirestoreMoviesRepository
from app.infrastructure.profiles_firestore_repo import FirestoreProfilesRepository

router = APIRouter(prefix="/library/{profile_id}", tags=["Library"])


def get_library_service():
    return LibraryService(
        FirestoreLibraryRepository(),
        FirestoreMoviesRepository(),
        FirestoreProfilesRepository(),
    )


async def run_for_owner(coro):
    """Converte erros de dono do perfil em respostas HTTP."""
    try:
        return await coro
    except ProfileNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Perfil nao encontrado")
    except ProfileForbiddenError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Este perfil pertence a outra conta")


# ---------- Continuar assistindo ----------

@router.put("/progress/{movie_id}", response_model=ProgressResponse)
async def save_progress(
    profile_id: str,
    movie_id: str,
    body: ProgressUpdate,
    service: LibraryService = Depends(get_library_service),
    current_user: dict = Depends(get_current_user),
):
    """Salva a posicao do filme. Com 95% ou mais assistido, o filme sai do continuar assistindo."""
    return await run_for_owner(service.save_progress(
        current_user["uid"], profile_id, movie_id, body.position_seconds, body.duration_seconds
    ))


@router.delete("/progress/{movie_id}", status_code=204)
async def delete_progress(
    profile_id: str,
    movie_id: str,
    service: LibraryService = Depends(get_library_service),
    current_user: dict = Depends(get_current_user),
):
    await run_for_owner(service.delete_progress(current_user["uid"], profile_id, movie_id))
    return None


@router.get("/continue-watching")
async def continue_watching(
    profile_id: str,
    limit: int = Query(20, ge=1, le=50),
    service: LibraryService = Depends(get_library_service),
    current_user: dict = Depends(get_current_user),
):
    """Filmes em andamento (mais recentes primeiro) com position_seconds e duration_seconds."""
    return await run_for_owner(service.continue_watching(current_user["uid"], profile_id, limit))


# ---------- Minha lista ----------

@router.get("/favorites")
async def list_favorites(
    profile_id: str,
    limit: int = Query(50, ge=1, le=100),
    service: LibraryService = Depends(get_library_service),
    current_user: dict = Depends(get_current_user),
):
    return await run_for_owner(service.favorites(current_user["uid"], profile_id, limit))


@router.put("/favorites/{movie_id}", response_model=FavoriteResponse)
async def add_favorite(
    profile_id: str,
    movie_id: str,
    service: LibraryService = Depends(get_library_service),
    current_user: dict = Depends(get_current_user),
):
    return await run_for_owner(service.add_favorite(current_user["uid"], profile_id, movie_id))


@router.delete("/favorites/{movie_id}", response_model=FavoriteResponse)
async def remove_favorite(
    profile_id: str,
    movie_id: str,
    service: LibraryService = Depends(get_library_service),
    current_user: dict = Depends(get_current_user),
):
    return await run_for_owner(service.remove_favorite(current_user["uid"], profile_id, movie_id))


# ---------- Status ----------

@router.get("/status/{movie_id}", response_model=MovieStatusResponse)
async def movie_status(
    profile_id: str,
    movie_id: str,
    service: LibraryService = Depends(get_library_service),
    current_user: dict = Depends(get_current_user),
):
    """Se o filme esta na Minha lista e onde o perfil parou."""
    return await run_for_owner(service.movie_status(current_user["uid"], profile_id, movie_id))
