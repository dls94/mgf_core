from uuid import UUID

from magnify_core.application.ports.release_repository import ReleaseRepositoryPort
from magnify_core.domain.models import Release


class PublishRelease:
    """Publie une sortie sur la vitrine (pochette et au moins un morceau requis)."""

    def __init__(self, repository: ReleaseRepositoryPort) -> None:
        self.repository = repository

    async def execute(self, release_id: UUID) -> Release | None:
        release = await self.repository.get_by_id(release_id)

        if release is None:
            return None

        release.publish()

        return await self.repository.save(release)


class UnpublishRelease:
    """Repasse une sortie en brouillon (elle quitte aussi la une)."""

    def __init__(self, repository: ReleaseRepositoryPort) -> None:
        self.repository = repository

    async def execute(self, release_id: UUID) -> Release | None:
        release = await self.repository.get_by_id(release_id)

        if release is None:
            return None

        release.unpublish()

        return await self.repository.save(release)
