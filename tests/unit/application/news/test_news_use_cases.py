from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from magnify_core.application.use_cases.news import (
    CreateNews,
    DeleteNews,
    GetNews,
    ListNews,
    PublishNews,
    UnpublishNews,
    UpdateNews,
)
from magnify_core.domain.models import News
from tests.fakes.news_repository import InMemoryNewsRepository


async def test_create_news_saves_a_draft():
    repository = InMemoryNewsRepository()

    news = await CreateNews(repository).execute(
        title="Nouvelle sortie",
        content="Le single arrive vendredi.",
        cover_image_url="https://example.com/cover.jpg",
    )

    assert news.id in repository.news
    assert news.is_published is False
    assert news.cover_image_url == "https://example.com/cover.jpg"


async def test_create_news_rejects_blank_title():
    repository = InMemoryNewsRepository()

    with pytest.raises(ValueError):
        await CreateNews(repository).execute(title=" ", content="Contenu")

    assert repository.news == {}


async def test_get_news_returns_none_when_unknown():
    repository = InMemoryNewsRepository()

    assert await GetNews(repository).execute(uuid4()) is None


async def test_list_news_returns_all_for_admin():
    repository = InMemoryNewsRepository()
    draft = await repository.save(News(title="Brouillon", content="..."))
    published = News(title="Publiée", content="...")
    published.publish()
    await repository.save(published)

    result = await ListNews(repository).execute()

    assert {item.id for item in result} == {draft.id, published.id}


async def test_list_published_news_hides_drafts_most_recent_first():
    repository = InMemoryNewsRepository()
    await repository.save(News(title="Brouillon", content="..."))
    older = News(title="Ancienne", content="...")
    older.publish()
    older.published_at = datetime.now(UTC) - timedelta(days=3)
    await repository.save(older)
    newer = News(title="Récente", content="...")
    newer.publish()
    await repository.save(newer)

    result = await ListNews(repository).execute_published()

    assert [item.title for item in result] == ["Récente", "Ancienne"]


async def test_update_news_changes_fields():
    repository = InMemoryNewsRepository()
    news = await repository.save(News(title="Titre", content="Contenu"))

    updated = await UpdateNews(repository).execute(
        news.id, title="Nouveau titre", content="Nouveau contenu"
    )

    assert updated is not None
    assert updated.title == "Nouveau titre"
    assert repository.news[news.id].content == "Nouveau contenu"


async def test_update_news_returns_none_when_unknown():
    repository = InMemoryNewsRepository()

    assert await UpdateNews(repository).execute(uuid4(), title="x") is None


async def test_publish_and_unpublish_news():
    repository = InMemoryNewsRepository()
    news = await repository.save(News(title="Titre", content="Contenu"))

    published = await PublishNews(repository).execute(news.id)
    assert published is not None and published.is_published is True

    unpublished = await UnpublishNews(repository).execute(news.id)
    assert unpublished is not None and unpublished.is_published is False


async def test_publish_news_returns_none_when_unknown():
    repository = InMemoryNewsRepository()

    assert await PublishNews(repository).execute(uuid4()) is None
    assert await UnpublishNews(repository).execute(uuid4()) is None


async def test_delete_news():
    repository = InMemoryNewsRepository()
    news = await repository.save(News(title="Titre", content="Contenu"))

    assert await DeleteNews(repository).execute(news.id) is True
    assert await DeleteNews(repository).execute(news.id) is False


async def test_create_and_update_news_link():
    repository = InMemoryNewsRepository()

    news = await CreateNews(repository).execute(
        title="Live YouTube",
        content="Retrouvez-nous sur YouTube.",
        link_url="https://www.youtube.com/@magnify",
    )
    assert news.link_url == "https://www.youtube.com/@magnify"

    updated = await UpdateNews(repository).execute(
        news_id=news.id, link_url=None, link_url_provided=True
    )
    assert updated is not None
    assert updated.link_url is None
