from typing import Protocol
from uuid import UUID

from magnify_core.domain.models import ContactMessage


class ContactMessageRepositoryPort(Protocol):
    async def save(self, message: ContactMessage) -> ContactMessage:
        ...

    async def get_by_id(self, message_id: UUID) -> ContactMessage | None:
        ...

    async def list_all(self) -> list[ContactMessage]:
        """Messages du plus récent au plus ancien."""
        ...

    async def delete(self, message_id: UUID) -> bool:
        ...
