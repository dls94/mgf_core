from datetime import UTC, datetime

import pytest

from magnify_core.domain.models import News


def make_news(**kwargs) -> News:
    defaults = {
        "title": "Magnify signe un nouvel artiste",
        "content": "Le label accueille un nouveau talent.",
    }
    defaults.update(kwargs)
    return News(**defaults)


def test_news_is_draft_by_default():
    news = make_news()

    assert news.is_published is False
    assert news.published_at is None
    assert news.cover_image_url is None


@pytest.mark.parametrize("title", ["", "   "])
def test_news_requires_title(title):
    with pytest.raises(ValueError, match="Le titre de l'actualité est obligatoire."):
        make_news(title=title)


@pytest.mark.parametrize("content", ["", "   "])
def test_news_requires_content(content):
    with pytest.raises(ValueError, match="Le contenu de l'actualité est obligatoire."):
        make_news(content=content)


def test_publish_sets_publication_date():
    news = make_news()
    before = datetime.now(UTC)

    news.publish()

    assert news.is_published is True
    assert news.published_at is not None
    assert news.published_at >= before


def test_publish_twice_is_rejected():
    news = make_news()
    news.publish()

    with pytest.raises(ValueError, match="L'actualité est déjà publiée."):
        news.publish()


def test_unpublish_returns_news_to_draft():
    news = make_news()
    news.publish()

    news.unpublish()

    assert news.is_published is False
    assert news.published_at is None


def test_unpublish_draft_is_rejected():
    news = make_news()

    with pytest.raises(ValueError, match="L'actualité n'est pas publiée."):
        news.unpublish()


def test_update_content_changes_given_fields_only():
    news = make_news(cover_image_url="https://example.com/a.jpg")

    news.update_content(title="Nouveau titre")

    assert news.title == "Nouveau titre"
    assert news.content == "Le label accueille un nouveau talent."
    assert news.cover_image_url == "https://example.com/a.jpg"


def test_update_content_rejects_blank_title():
    news = make_news()

    with pytest.raises(ValueError, match="Le titre de l'actualité est obligatoire."):
        news.update_content(title="  ")


def test_update_content_rejects_blank_content():
    news = make_news()

    with pytest.raises(ValueError, match="Le contenu de l'actualité est obligatoire."):
        news.update_content(content="  ")


def test_update_content_can_clear_cover_image():
    news = make_news(cover_image_url="https://example.com/a.jpg")

    news.update_content(cover_image_url=None, cover_image_url_provided=True)

    assert news.cover_image_url is None


def test_news_has_no_link_by_default():
    assert make_news().link_url is None


def test_update_content_sets_and_clears_link():
    news = make_news()

    news.update_content(link_url="https://www.youtube.com/@magnify")
    assert news.link_url == "https://www.youtube.com/@magnify"

    news.update_content(title="Autre titre")
    assert news.link_url == "https://www.youtube.com/@magnify"

    news.update_content(link_url=None, link_url_provided=True)
    assert news.link_url is None
