from uuid import UUID

from magnify_core.domain.models import Release


class InMemoryReleaseRepository:
    def __init__(self) -> None:
        self.releases: dict[UUID, Release] = {}

    async def save(self, release: Release) -> Release:
        self.releases[release.id] = release
        return release

    async def get_by_id(self, release_id: UUID) -> Release | None:
        return self.releases.get(release_id)

    async def list_all(self) -> list[Release]:
        return list(self.releases.values())

    async def delete(self, release_id: UUID) -> bool:
        if release_id not in self.releases:
            return False

        del self.releases[release_id]
        return True

    async def list_by_artist_id(self, artist_id: UUID) -> list[Release]:
        return [
            release
            for release in self.releases.values()
            if release.artist_id == artist_id
        ]

    async def get_featured(self) -> Release | None:
        return next(
            (release for release in self.releases.values() if release.is_featured),
            None,
        )
