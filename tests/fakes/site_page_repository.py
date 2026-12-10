from magnify_core.domain.models import SitePage


class InMemorySitePageRepository:
    def __init__(self) -> None:
        self.pages: dict[str, SitePage] = {}

    async def get_by_slug(self, slug: str) -> SitePage | None:
        return self.pages.get(slug)

    async def save(self, page: SitePage) -> SitePage:
        self.pages[page.slug] = page
        return page
