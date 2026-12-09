from magnify_core.application.ports.news_repository import NewsRepositoryPort
from magnify_core.domain.models import News


class ListNews:
    def __init__(self, repository: NewsRepositoryPort) -> None:
        self.repository = repository

    async def execute(self) -> list[News]:
        return await self.repository.list_all()

    async def execute_published(self) -> list[News]:
        return await self.repository.list_published()
