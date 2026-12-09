from typing import Protocol
from uuid import UUID

from magnify_core.domain.models import Release


class ReleaseRepositoryPort(Protocol):
    async def save(self, release: Release) -> Release:
        ...

    async def get_by_id(self, release_id: UUID) -> Release | None:
        ...

    async def list_all(self) -> list[Release]:
        ...

    async def delete(self, release_id: UUID) -> bool:
        ...

    async def list_by_artist_id(self, artist_id: UUID) -> list[Release]:
        ...

    async def get_featured(self) -> Release | None:
        """Sortie actuellement « à la une », s'il y en a une."""
        ...
