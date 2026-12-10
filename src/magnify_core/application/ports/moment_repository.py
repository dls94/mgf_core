from typing import Protocol
from uuid import UUID

from magnify_core.domain.models import Moment


class MomentRepositoryPort(Protocol):
    async def save(self, moment: Moment) -> Moment:
        """Sauvegarde un passage Magnify Moments."""
        ...

    async def get_by_id(self, moment_id: UUID) -> Moment | None:
        """Récupère un passage par son ID."""
        ...

    async def list_all(self) -> list[Moment]:
        """Tous les passages, brouillons compris (back-office), plus récents d'abord."""
        ...

    async def list_published(self) -> list[Moment]:
        """Passages publiés, du plus récent (date d'enregistrement) au plus ancien."""
        ...

    async def delete(self, moment_id: UUID) -> bool:
        """Supprime un passage."""
        ...
