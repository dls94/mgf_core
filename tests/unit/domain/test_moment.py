from datetime import date

import pytest

from magnify_core.domain.models import Moment


def make_moment(**kwargs) -> Moment:
    defaults = {
        "guest_name": "Jane Doe",
        "youtube_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    }
    defaults.update(kwargs)
    return Moment(**defaults)


def test_moment_is_draft_by_default():
    moment = make_moment()

    assert moment.is_published is False
    assert moment.published_at is None
    assert moment.title is None
    assert moment.recorded_on is None


@pytest.mark.parametrize("guest_name", ["", "   "])
def test_moment_requires_guest_name(guest_name):
    with pytest.raises(ValueError, match="Le nom de l'artiste invité est obligatoire."):
        make_moment(guest_name=guest_name)


@pytest.mark.parametrize(
    "url",
    ["", "https://vimeo.com/123", "pas une url", "https://www.youtube.com/"],
)
def test_moment_requires_valid_youtube_url(url):
    with pytest.raises(ValueError, match="Le lien YouTube n'est pas valide."):
        make_moment(youtube_url=url)


@pytest.mark.parametrize(
    ("url", "video_id"),
    [
        ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://youtube.com/watch?feature=x&v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://youtu.be/dQw4w9WgXcQ?si=abc", "dQw4w9WgXcQ"),
        ("https://m.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://www.youtube.com/live/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://www.youtube.com/embed/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://www.youtube.com/shorts/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
    ],
)
def test_moment_extracts_youtube_video_id(url, video_id):
    assert make_moment(youtube_url=url).youtube_video_id == video_id


def test_moment_thumbnail_url_comes_from_youtube():
    moment = make_moment()

    assert moment.thumbnail_url == "https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg"


def test_moment_publish_and_unpublish():
    moment = make_moment()

    moment.publish()
    assert moment.is_published is True
    assert moment.published_at is not None

    with pytest.raises(ValueError):
        moment.publish()

    moment.unpublish()
    assert moment.is_published is False
    assert moment.published_at is None

    with pytest.raises(ValueError):
        moment.unpublish()


def test_moment_update_details_changes_given_fields_only():
    moment = make_moment(title="Session acoustique", description="Live")

    moment.update_details(guest_name="John", recorded_on=date(2026, 5, 1))

    assert moment.guest_name == "John"
    assert moment.recorded_on == date(2026, 5, 1)
    assert moment.title == "Session acoustique"
    assert moment.description == "Live"


def test_moment_update_details_can_clear_optional_fields():
    moment = make_moment(
        title="Session", description="Live", recorded_on=date(2026, 5, 1)
    )

    moment.update_details(clear={"title", "description", "recorded_on"})

    assert moment.title is None
    assert moment.description is None
    assert moment.recorded_on is None


def test_moment_update_details_validates():
    moment = make_moment()

    with pytest.raises(ValueError):
        moment.update_details(youtube_url="https://vimeo.com/1")
    with pytest.raises(ValueError):
        moment.update_details(guest_name=" ")
