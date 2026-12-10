from uuid import UUID

from magnify_core.application.exceptions import InvalidPasswordError
from magnify_core.application.ports.password_hasher import PasswordHasherPort
from magnify_core.application.ports.user_repository import UserRepositoryPort

MIN_PASSWORD_LENGTH = 8


class ChangePassword:
    """Un utilisateur connecté change son propre mot de passe."""

    def __init__(
        self,
        repository: UserRepositoryPort,
        password_hasher: PasswordHasherPort,
    ) -> None:
        self.repository = repository
        self.password_hasher = password_hasher

    async def execute(
        self,
        user_id: UUID,
        *,
        current_password: str,
        new_password: str,
    ) -> None:
        user = await self.repository.get_by_id(user_id)

        if user is None or not self.password_hasher.verify(
            current_password, user.password_hash
        ):
            raise InvalidPasswordError("Le mot de passe actuel est incorrect.")

        if len(new_password) < MIN_PASSWORD_LENGTH:
            raise InvalidPasswordError(
                f"Le nouveau mot de passe doit faire au moins "
                f"{MIN_PASSWORD_LENGTH} caractères."
            )

        if new_password == current_password:
            raise InvalidPasswordError(
                "Le nouveau mot de passe doit être différent de l'actuel."
            )

        user.password_hash = self.password_hasher.hash(new_password)
        await self.repository.save(user)
