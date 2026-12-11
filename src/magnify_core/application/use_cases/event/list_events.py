from magnify_core.application.ports.event_repository import EventRepositoryPort
from magnify_core.domain.models import Event


class ListEvents:
    def __init__(self, repository: EventRepositoryPort) -> None:
        self.repository = repository

    async def execute(self) -> list[Event]:
        return await self.repository.list_all()

    async def execute_upcoming(self) -> list[Event]:
        return await self.repository.list_upcoming()

    async def execute_published(self) -> list[Event]:
        """Événements visibles sur la vitrine."""
        return [
            event for event in await self.repository.list_all() if event.is_published
        ]

    async def execute_upcoming_published(self) -> list[Event]:
        return [
            event
            for event in await self.repository.list_upcoming()
            if event.is_published
        ]
