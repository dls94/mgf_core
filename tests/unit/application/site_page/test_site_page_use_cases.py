import pytest

from magnify_core.application.use_cases.site_page import GetSitePage, SaveSitePage
from tests.fakes.site_page_repository import InMemorySitePageRepository


async def test_get_site_page_returns_none_when_missing():
    repository = InMemorySitePageRepository()

    assert await GetSitePage(repository).execute("magnify-moments") is None


async def test_save_site_page_creates_then_updates():
    repository = InMemorySitePageRepository()

    created = await SaveSitePage(repository).execute(
        slug="magnify-moments", title="Magnify Moments", body="Intro"
    )
    updated = await SaveSitePage(repository).execute(
        slug="magnify-moments", title="Magnify Moments", body="Nouveau texte"
    )

    assert created.slug == updated.slug
    page = await GetSitePage(repository).execute("magnify-moments")
    assert page.body == "Nouveau texte"
    assert len(repository.pages) == 1


async def test_save_site_page_validates():
    with pytest.raises(ValueError):
        await SaveSitePage(InMemorySitePageRepository()).execute(
            slug="magnify-moments", title="", body=""
        )
