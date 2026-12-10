from uuid import UUID

from magnify_core.application.exceptions import ArtistNotFoundError
from magnify_core.application.ports.artist_repository import ArtistRepositoryPort
from magnify_core.application.ports.user_repository import UserRepositoryPort
from magnify_core.application.use_cases.user.admin_rights import ensure_can_update
from magnify_core.domain.models import User, UserRole


class UpdateUser:
    def __init__(
            self,
            repository: UserRepositoryPort,
            artist_repository: ArtistRepositoryPort
    ) -> None:
        self.repository = repository
        self.artist_repository = artist_repository

    async def execute(
        self,
        user_id: UUID,
        *,
        actor: User,
        email: str | None = None,
        role: UserRole | None = None,
        artist_id: UUID | None = None,
        artist_id_provided: bool = False,
        is_active: bool | None = None,
    ) -> User | None:
        user = await self.repository.get_by_id(user_id)

        if user is None:
            return None

        target_role = role if role is not None else user.role
        target_is_active = is_active if is_active is not None else user.is_active
        ensure_can_update(actor, user, target_role, target_is_active)

        if email is not None:
            if not email.strip():
                raise ValueError("L'email est obligatoire.")
            if "@" not in email:
                raise ValueError("L'email est invalide.")
            user.email = email

        if artist_id_provided and artist_id is not None:
            artist = await self.artist_repository.get_by_id(artist_id)

            if artist is None:
                raise ArtistNotFoundError("Artist not found")

        if target_role == UserRole.ARTIST:
            if artist_id_provided:
                if artist_id is None:
                    raise ValueError(
                        "Un utilisateur ARTIST doit être associé à un artiste."
                    )

                user.artist_id = artist_id
            elif user.artist_id is None:
                raise ValueError(
                    "Un utilisateur ARTIST doit être associé à un artiste."
                )


        elif target_role == UserRole.ADMIN and (
                role == UserRole.ADMIN or artist_id_provided
        ):
            user.artist_id = artist_id

        user.role = target_role

        if is_active is not None:
            if is_active and not user.is_active:
                user.activate()
            elif not is_active and user.is_active:
                user.deactivate()

        return await self.repository.save(user)