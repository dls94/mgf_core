from magnify_core.application.ports.artist_repository import ArtistRepositoryPort
from magnify_core.domain.models import Artist


class ListArtists:

    def __init__(self, repository: ArtistRepositoryPort) -> None:
        self.repository = repository

    async def execute(self, include_former: bool = True) -> list[Artist]:
        artists = await self.repository.list_all()
        if include_former:
            return artists
        return [artist for artist in artists if not artist.is_former]
