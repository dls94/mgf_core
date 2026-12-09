from uuid import UUID

from magnify_core.application.ports.event_repository import EventRepositoryPort
from magnify_core.domain.models import Event


class PublishEvent:
    def __init__(self, repository: EventRepositoryPort) -> None:
        self.repository = repository

    async def execute(self, event_id: UUID) -> Event | None:
        event = await self.repository.get_by_id(event_id)

        if event is None:
            return None

        event.publish()

        return await self.repository.save(event)


class UnpublishEvent:
    def __init__(self, repository: EventRepositoryPort) -> None:
        self.repository = repository

    async def execute(self, event_id: UUID) -> Event | None:
        event = await self.repository.get_by_id(event_id)

        if event is None:
            return None

        event.unpublish()

        return await self.repository.save(event)
