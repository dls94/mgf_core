from magnify_core.application.ports.site_page_repository import SitePageRepositoryPort
from magnify_core.domain.models import SitePage


class GetSitePage:
    def __init__(self, repository: SitePageRepositoryPort) -> None:
        self.repository = repository

    async def execute(self, slug: str) -> SitePage | None:
        return await self.repository.get_by_slug(slug)


class SaveSitePage:
    def __init__(self, repository: SitePageRepositoryPort) -> None:
        self.repository = repository

    async def execute(self, slug: str, title: str, body: str) -> SitePage:
        page = await self.repository.get_by_slug(slug)

        if page is None:
            page = SitePage(slug=slug, title=title, body=body)
        else:
            page.update(title=title, body=body)

        return await self.repository.save(page)


__all__ = ["GetSitePage", "SaveSitePage"]
