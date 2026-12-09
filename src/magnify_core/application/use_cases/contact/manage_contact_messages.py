from uuid import UUID

from magnify_core.application.ports.contact_message_repository import (
    ContactMessageRepositoryPort,
)
from magnify_core.domain.models import ContactMessage


class ListContactMessages:
    def __init__(self, repository: ContactMessageRepositoryPort) -> None:
        self.repository = repository

    async def execute(self) -> list[ContactMessage]:
        return await self.repository.list_all()


class GetContactMessage:
    def __init__(self, repository: ContactMessageRepositoryPort) -> None:
        self.repository = repository

    async def execute(self, message_id: UUID) -> ContactMessage | None:
        return await self.repository.get_by_id(message_id)


class MarkContactMessageAsRead:
    def __init__(self, repository: ContactMessageRepositoryPort) -> None:
        self.repository = repository

    async def execute(self, message_id: UUID) -> ContactMessage | None:
        message = await self.repository.get_by_id(message_id)

        if message is None:
            return None

        message.mark_as_read()

        return await self.repository.save(message)


class DeleteContactMessage:
    def __init__(self, repository: ContactMessageRepositoryPort) -> None:
        self.repository = repository

    async def execute(self, message_id: UUID) -> bool:
        return await self.repository.delete(message_id)
