from uuid import UUID

from magnify_core.domain.models import News


class InMemoryNewsRepository:
    def __init__(self) -> None:
        self.news: dict[UUID, News] = {}

    async def save(self, news: News) -> News:
        self.news[news.id] = news
        return news

    async def get_by_id(self, news_id: UUID) -> News | None:
        return self.news.get(news_id)

    async def list_all(self) -> list[News]:
        return sorted(
            self.news.values(), key=lambda item: item.created_at, reverse=True
        )

    async def list_published(self) -> list[News]:
        return sorted(
            (item for item in self.news.values() if item.is_published),
            key=lambda item: item.published_at,
            reverse=True,
        )

    async def delete(self, news_id: UUID) -> bool:
        if news_id not in self.news:
            return False

        del self.news[news_id]
        return True
