from magnify_core.application.ports.news_repository import NewsRepositoryPort
from magnify_core.domain.models import News


class CreateNews:
    def __init__(self, repository: NewsRepositoryPort) -> None:
        self.repository = repository

    async def execute(
        self,
        title: str,
        content: str,
        cover_image_url: str | None = None,
        link_url: str | None = None,
    ) -> News:
        news = News(
            title=title,
            content=content,
            cover_image_url=cover_image_url,
            link_url=link_url,
        )

        return await self.repository.save(news)
