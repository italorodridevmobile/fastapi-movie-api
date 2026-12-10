from abc import ABC, abstractmethod

class IMovieRepository(ABC):
    @abstractmethod
    async def save(self, movie_data: dict):
        pass

    @abstractmethod
    async def get_all(self, page: int = 1, limit: int = 5):
        pass
    
    @abstractmethod
    async def get_by_category(self, category_id: str, page: int = 1, limit: int = 5) -> list:
        """Busca filmes que contenham o ID da categoria no array"""
        pass
    
    @abstractmethod
    async def upload_image(self, file_bytes: bytes, filename: str, content_type: str):
        pass
    
    @abstractmethod
    async def get_by_id(self, movie_id: str):
        """Retorna o filme ou None se nao existir"""
        pass

    @abstractmethod
    async def get_by_ids(self, movie_ids: list) -> dict:
        """Retorna {movie_id: filme} somente para os filmes existentes"""
        pass

    @abstractmethod
    async def search_by_title(self, query_text: str) -> list:
        """
        Buscar filmes no banco de dados com base no trecho do titulo
        """
        pass
    
class ICategoryRepository(ABC):
    @abstractmethod
    async def create(self, data: dict) -> dict:
        """Cria uma nova categoria re torna o dicionario com id gerado"""
        pass
    
    @abstractmethod
    async def get_all(self) -> list:
        """Retorna uma lista de dicionarios com todas as categorias"""
        pass
    
class IProfileRepository(ABC):
    
    @abstractmethod
    async def save_profile(self, account_id: str, profile_data: dict) -> dict:
        """
        Grava um perfil desacoplado na colecao raiz 'profiles' do firestore,
        vinculando ao ID da conta do titular (account_id)
        """
        pass
    
    @abstractmethod
    async def get_user_profiles(self, account_id: str) -> list:
        """
        Busca e rotorna todos os perfis ativos que pertencem
        a mesma conta titular (account_id)
        """
        pass

    @abstractmethod
    async def get_profile(self, profile_id: str):
        """Retorna o perfil (com account_id) ou None se nao existir"""
        pass


class ILibraryRepository(ABC):
    """Progresso (continuar assistindo) e favoritos (minha lista) por perfil."""

    @abstractmethod
    async def get_progress(self, profile_id: str, movie_id: str):
        pass

    @abstractmethod
    async def save_progress(self, profile_id: str, movie_id: str, data: dict):
        pass

    @abstractmethod
    async def delete_progress(self, profile_id: str, movie_id: str):
        pass

    @abstractmethod
    async def list_progress(self, profile_id: str, limit: int) -> list:
        """Itens de progresso do mais recente para o mais antigo"""
        pass

    @abstractmethod
    async def is_favorite(self, profile_id: str, movie_id: str) -> bool:
        pass

    @abstractmethod
    async def add_favorite(self, profile_id: str, movie_id: str, data: dict):
        pass

    @abstractmethod
    async def remove_favorite(self, profile_id: str, movie_id: str):
        pass

    @abstractmethod
    async def list_favorites(self, profile_id: str, limit: int) -> list:
        """Favoritos do mais recente para o mais antigo"""
        pass
