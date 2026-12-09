from uuid import UUID

from magnify_core.domain.models import ContactMessage


class InMemoryContactMessageRepository:
    def __init__(self) -> None:
        self.messages: dict[UUID, ContactMessage] = {}

    async def save(self, message: ContactMessage) -> ContactMessage:
        self.messages[message.id] = message
        return message

    async def get_by_id(self, message_id: UUID) -> ContactMessage | None:
        return self.messages.get(message_id)

    async def list_all(self) -> list[ContactMessage]:
        return sorted(
            self.messages.values(), key=lambda item: item.created_at, reverse=True
        )

    async def delete(self, message_id: UUID) -> bool:
        if message_id not in self.messages:
            return False

        del self.messages[message_id]
        return True


class RecordingContactNotifier:
    def __init__(self, fail: bool = False) -> None:
        self.notified: list[ContactMessage] = []
        self.fail = fail

    async def notify(self, message: ContactMessage) -> None:
        if self.fail:
            raise ConnectionError("SMTP indisponible")

        self.notified.append(message)
