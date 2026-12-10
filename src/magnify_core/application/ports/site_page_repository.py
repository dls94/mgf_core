from typing import Protocol

from magnify_core.domain.models import SitePage


class SitePageRepositoryPort(Protocol):
    async def get_by_slug(self, slug: str) -> SitePage | None:
        """Récupère une page de contenu par son identifiant."""
        ...

    async def save(self, page: SitePage) -> SitePage:
        """Crée ou met à jour une page de contenu."""
        ...
