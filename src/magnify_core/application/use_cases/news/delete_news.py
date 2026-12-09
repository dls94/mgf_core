from uuid import UUID

from magnify_core.application.ports.news_repository import NewsRepositoryPort


class DeleteNews:
    def __init__(self, repository: NewsRepositoryPort) -> None:
        self.repository = repository

    async def execute(self, news_id: UUID) -> bool:
        return await self.repository.delete(news_id)
