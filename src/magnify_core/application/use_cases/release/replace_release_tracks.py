from dataclasses import dataclass
from uuid import UUID

from magnify_core.application.ports.release_repository import ReleaseRepositoryPort
from magnify_core.domain.models import Release, Track


@dataclass(frozen=True)
class TrackInput:
    title: str
    duration_seconds: int
    isrc: str | None = None


class ReplaceReleaseTracks:
    """Remplace la liste des morceaux d'une sortie (ordre = numéro de piste)."""

    def __init__(self, repository: ReleaseRepositoryPort) -> None:
        self.repository = repository

    async def execute(
        self,
        release_id: UUID,
        tracks: list[TrackInput],
    ) -> Release | None:
        release = await self.repository.get_by_id(release_id)

        if release is None:
            return None

        release.replace_tracks(
            [
                Track(
                    title=track.title,
                    duration_seconds=track.duration_seconds,
                    isrc=track.isrc or None,
                )
                for track in tracks
            ]
        )

        return await self.repository.save(release)
