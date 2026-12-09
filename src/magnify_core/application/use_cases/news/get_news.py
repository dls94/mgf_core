from uuid import UUID

from magnify_core.application.ports.news_repository import NewsRepositoryPort
from magnify_core.domain.models import News


class GetNews:
    def __init__(self, repository: NewsRepositoryPort) -> None:
        self.repository = repository

    async def execute(self, news_id: UUID) -> News | None:
        return await self.repository.get_by_id(news_id)
