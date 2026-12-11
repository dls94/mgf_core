from uuid import UUID

from magnify_core.application.ports.news_repository import NewsRepositoryPort
from magnify_core.domain.models import News


class UpdateNews:
    def __init__(self, repository: NewsRepositoryPort) -> None:
        self.repository = repository

    async def execute(
        self,
        news_id: UUID,
        title: str | None = None,
        content: str | None = None,
        cover_image_url: str | None = None,
        cover_image_url_provided: bool = False,
        link_url: str | None = None,
        link_url_provided: bool = False,
    ) -> News | None:
        news = await self.repository.get_by_id(news_id)

        if news is None:
            return None

        news.update_content(
            title=title,
            content=content,
            cover_image_url=cover_image_url,
            cover_image_url_provided=cover_image_url_provided,
            link_url=link_url,
            link_url_provided=link_url_provided,
        )

        return await self.repository.save(news)
