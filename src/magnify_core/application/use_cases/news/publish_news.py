from uuid import UUID

from magnify_core.application.ports.news_repository import NewsRepositoryPort
from magnify_core.domain.models import News


class PublishNews:
    def __init__(self, repository: NewsRepositoryPort) -> None:
        self.repository = repository

    async def execute(self, news_id: UUID) -> News | None:
        news = await self.repository.get_by_id(news_id)

        if news is None:
            return None

        news.publish()

        return await self.repository.save(news)


class UnpublishNews:
    def __init__(self, repository: NewsRepositoryPort) -> None:
        self.repository = repository

    async def execute(self, news_id: UUID) -> News | None:
        news = await self.repository.get_by_id(news_id)

        if news is None:
            return None

        news.unpublish()

        return await self.repository.save(news)
