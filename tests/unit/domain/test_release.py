from datetime import UTC, date, datetime
from uuid import UUID

import pytest

from magnify_core.domain.models import Release, ReleaseType, Track

ARTIST_ID = UUID("12345678-1234-5678-1234-567812345678")

def make_release(**kwargs) -> Release:
    defaults = {
        "title": "Echo Urbain",
        "artist_id": ARTIST_ID,
        "release_type": ReleaseType.SINGLE,
        "release_date": date(2026, 9, 1),
    }
    defaults.update(kwargs)
    return Release(**defaults)

def test_release_can_be_created_without_tracks():
    release = make_release()

    assert release.title == "Echo Urbain"
    assert release.tracks == []
    assert release.is_published is False

def test_add_track_adds_track_number_one():
    release = make_release()

    release.add_track(
        title="Intro",
        duration_seconds=180,
    )

    assert len(release.tracks) == 1
    assert release.tracks[0].title == "Intro"
    assert release.tracks[0].track_number == 1

def test_add_track_increments_track_number():
    release = make_release()

    release.add_track("Intro", 120)
    release.add_track("Echo Urbain", 210)
    release.add_track("Outro", 150)

    assert [track.track_number for track in release.tracks] == [1, 2, 3]

def test_release_cannot_be_published_without_tracks():
    release = make_release(
        cover_url="https://example.com/cover.jpg"
    )

    assert release.can_be_published() is False

def test_release_cannot_be_published_without_cover():
    release = make_release()

    release.add_track("Echo Urbain", 210)

    assert release.can_be_published() is False

def test_release_can_be_published_with_cover_and_track():
    release = make_release(
        cover_url="https://example.com/cover.jpg"
    )

    release.add_track("Echo Urbain", 210)

    assert release.can_be_published() is True

def test_publish_publishes_valid_release():
    release = make_release(
        cover_url="https://example.com/cover.jpg"
    )
    release.add_track("Echo Urbain", 210)

    release.publish()

    assert release.is_published is True

def test_publish_rejects_invalid_release():
    release = make_release()

    with pytest.raises(ValueError, match="Impossible de publier"):
        release.publish()

    assert release.is_published is False

def test_track_requires_a_title():
    with pytest.raises(ValueError):
        Track(
            title="",
            duration_seconds=180,
        )

def test_track_rejects_blank_title():
    with pytest.raises(ValueError):
        Track(
            title="   ",
            duration_seconds=180,
        )

def test_track_requires_positive_duration():
    with pytest.raises(ValueError):
        Track(
            title="Echo Urbain",
            duration_seconds=0,
        )

def test_track_rejects_negative_duration():
    with pytest.raises(ValueError):
        Track(
            title="Echo Urbain",
            duration_seconds=-10,
        )

def test_cannot_publish_release_twice():
    release = make_release(
        cover_url="https://example.com/cover.jpg"
    )
    release.add_track("Echo Urbain", 210)

    release.publish()

    with pytest.raises(ValueError, match="déjà publiée"):
        release.publish()

def test_track_rejects_invalid_track_number():
    with pytest.raises(ValueError):
        Track(
            title="Echo Urbain",
            duration_seconds=210,
            track_number=0,
        )


def test_release_has_timezone_aware_creation_date():
    release = make_release()

    assert isinstance(release.created_at, datetime)
    assert release.created_at.tzinfo == UTC

def test_release_is_not_featured_by_default():
    assert make_release().is_featured is False


def test_feature_and_unfeature_release():
    release = make_publishable_release()
    release.publish()

    release.feature()
    assert release.is_featured is True

    release.unfeature()
    assert release.is_featured is False


def make_publishable_release(**kwargs) -> Release:
    release = make_release(cover_url="https://example.com/cover.jpg", **kwargs)
    release.add_track(title="Intro", duration_seconds=180)
    return release


def test_published_release_can_be_unpublished():
    release = make_publishable_release()
    release.publish()

    release.unpublish()

    assert release.is_published is False


def test_unpublish_also_removes_release_from_featured():
    release = make_publishable_release()
    release.publish()
    release.feature()

    release.unpublish()

    assert release.is_featured is False


def test_unpublished_release_cannot_be_unpublished():
    with pytest.raises(ValueError, match="n'est pas publiée"):
        make_release().unpublish()


def test_unpublished_release_cannot_be_featured():
    with pytest.raises(ValueError, match="publiée"):
        make_release().feature()


def test_replace_tracks_renumbers_tracks_in_order():
    release = make_publishable_release()

    release.replace_tracks(
        [
            Track(title="Un", duration_seconds=120, track_number=7),
            Track(title="Deux", duration_seconds=200, isrc="FRXXX2600001"),
        ]
    )

    assert [(t.title, t.track_number) for t in release.tracks] == [
        ("Un", 1),
        ("Deux", 2),
    ]
    assert release.tracks[1].isrc == "FRXXX2600001"


def test_published_release_must_keep_at_least_one_track():
    release = make_publishable_release()
    release.publish()

    with pytest.raises(ValueError, match="au moins un morceau"):
        release.replace_tracks([])

    assert len(release.tracks) == 1


def test_release_has_no_smart_link_by_default():
    assert make_release().smart_link_url is None


def test_update_profile_sets_smart_link():
    release = make_release()

    release.update_profile(smart_link_url="https://ampl.ink/paolaadams/release/tvm")

    assert release.smart_link_url == "https://ampl.ink/paolaadams/release/tvm"
