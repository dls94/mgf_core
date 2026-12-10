from uuid import UUID

from magnify_core.application.ports.user_repository import UserRepositoryPort
from magnify_core.application.use_cases.user.admin_rights import ensure_can_delete
from magnify_core.domain.models import User


class DeleteUser:
    def __init__(self, repository: UserRepositoryPort) -> None:
        self.repository = repository

    async def execute(self, user_id: UUID, *, actor: User) -> bool:
        user = await self.repository.get_by_id(user_id)

        if user is None:
            return False

        ensure_can_delete(actor, user)

        return await self.repository.delete(user_id)
