from uuid import UUID

from magnify_core.application.exceptions import AdminRightsError, ArtistNotFoundError
from magnify_core.application.ports.artist_repository import ArtistRepositoryPort
from magnify_core.application.ports.user_repository import UserRepositoryPort
from magnify_core.domain.models import User, UserRole


class CreateUser:
    def __init__(
        self,
        repository: UserRepositoryPort,
        artist_repository: ArtistRepositoryPort,
    ) -> None:
        self.repository = repository
        self.artist_repository = artist_repository

    async def execute(
        self,
        email: str,
        password_hash: str,
        role: UserRole = UserRole.ADMIN,
        artist_id: UUID | None = None,
        is_owner: bool = False,
    ) -> User:
        if is_owner and any(
            user.is_owner for user in await self.repository.list_all()
        ):
            raise AdminRightsError("Il y a déjà un propriétaire.")

        if artist_id is not None:
            artist = await self.artist_repository.get_by_id(artist_id)

            if artist is None:
                raise ArtistNotFoundError("Artist not found")

        user = User(
            email=email,
            password_hash=password_hash,
            role=role,
            artist_id=artist_id,
            is_owner=is_owner,
        )

        return await self.repository.save(user)