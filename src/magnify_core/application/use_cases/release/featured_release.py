from uuid import UUID

from magnify_core.application.ports.release_repository import ReleaseRepositoryPort
from magnify_core.domain.models import Release


class GetFeaturedRelease:
    def __init__(self, repository: ReleaseRepositoryPort) -> None:
        self.repository = repository

    async def execute(self) -> Release | None:
        return await self.repository.get_featured()


class FeatureRelease:
    """Met une sortie « à la une ». Une seule sortie peut l'être à la fois."""

    def __init__(self, repository: ReleaseRepositoryPort) -> None:
        self.repository = repository

    async def execute(self, release_id: UUID) -> Release | None:
        release = await self.repository.get_by_id(release_id)

        if release is None:
            return None

        current = await self.repository.get_featured()

        if current is not None and current.id != release.id:
            current.unfeature()
            await self.repository.save(current)

        release.feature()

        return await self.repository.save(release)


class UnfeatureRelease:
    def __init__(self, repository: ReleaseRepositoryPort) -> None:
        self.repository = repository

    async def execute(self, release_id: UUID) -> Release | None:
        release = await self.repository.get_by_id(release_id)

        if release is None:
            return None

        release.unfeature()

        return await self.repository.save(release)
