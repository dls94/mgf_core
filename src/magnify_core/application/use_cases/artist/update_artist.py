from uuid import UUID

from magnify_core.application.ports.artist_repository import ArtistRepositoryPort
from magnify_core.domain.models.artist import Artist


class UpdateArtist:
    def __init__(self, repository: ArtistRepositoryPort) -> None:
        self.repository = repository

    async def execute(
        self,
        artist_id: UUID,
        name: str | None = None,
        bio: str | None = None,
        picture_url: str | None = None,
        spotify_url: str | None = None,
        instagram_url: str | None = None,
        is_former: bool | None = None,
    ) -> Artist | None:
        artist = await self.repository.get_by_id(artist_id)

        if artist is None:
            return None

        artist.update_profile(
            name=name,
            bio=bio,
            picture_url=picture_url,
            spotify_url=spotify_url,
            instagram_url=instagram_url,
            is_former=is_former,
        )

        return await self.repository.save(artist)
