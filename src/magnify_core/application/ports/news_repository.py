from typing import Protocol
from uuid import UUID

from magnify_core.domain.models import News


class NewsRepositoryPort(Protocol):
    async def save(self, news: News) -> News:
        """Sauvegarde une actualité."""
        ...

    async def get_by_id(self, news_id: UUID) -> News | None:
        """Récupère une actualité par son ID."""
        ...

    async def list_all(self) -> list[News]:
        """Toutes les actualités, brouillons compris (back-office)."""
        ...

    async def list_published(self) -> list[News]:
        """Actualités publiées, de la plus récente à la plus ancienne."""
        ...

    async def delete(self, news_id: UUID) -> bool:
        """Supprime une actualité."""
        ...
