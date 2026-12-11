from magnify_core.application.ports.artist_repository import ArtistRepositoryPort
from magnify_core.domain.models import Artist


class CreateArtist:
    def __init__(self, repository: ArtistRepositoryPort) -> None:
        self.repository = repository

    async def execute(
        self,
        name: str,
        bio: str | None = None,
        picture_url: str | None = None,
        spotify_url: str | None = None,
        instagram_url: str | None = None,
        is_former: bool = False,
    ) -> Artist:
        artist = Artist(
            name=name,
            bio=bio,
            picture_url=picture_url,
            spotify_url=spotify_url,
            instagram_url=instagram_url,
            is_former=is_former,
        )

        return await self.repository.save(artist)
