from datetime import date
from uuid import uuid4

import pytest

from magnify_core.application.use_cases.release import (
    ListReleases,
    PublishRelease,
    ReplaceReleaseTracks,
    UnpublishRelease,
)
from magnify_core.application.use_cases.release.replace_release_tracks import (
    TrackInput,
)
from magnify_core.domain.models import Release, ReleaseType
from tests.fakes.release_repository import InMemoryReleaseRepository


def make_release(title: str = "Echo", *, publishable: bool = True) -> Release:
    release = Release(
        title=title,
        release_type=ReleaseType.SINGLE,
        release_date=date(2026, 11, 1),
        cover_url="https://example.com/cover.jpg" if publishable else None,
    )
    if publishable:
        release.add_track(title="Intro", duration_seconds=180)
    return release


async def test_publish_release():
    repository = InMemoryReleaseRepository()
    release = await repository.save(make_release())

    result = await PublishRelease(repository).execute(release.id)

    assert result is not None and result.is_published is True
    assert repository.releases[release.id].is_published is True


async def test_publish_release_without_cover_or_track_is_refused():
    repository = InMemoryReleaseRepository()
    release = await repository.save(make_release(publishable=False))

    with pytest.raises(ValueError, match="pochette"):
        await PublishRelease(repository).execute(release.id)


async def test_publish_unknown_release_returns_none():
    assert await PublishRelease(InMemoryReleaseRepository()).execute(uuid4()) is None


async def test_unpublish_release():
    repository = InMemoryReleaseRepository()
    release = make_release()
    release.publish()
    await repository.save(release)

    result = await UnpublishRelease(repository).execute(release.id)

    assert result is not None and result.is_published is False


async def test_unpublish_unknown_release_returns_none():
    assert await UnpublishRelease(InMemoryReleaseRepository()).execute(uuid4()) is None


async def test_list_published_releases_hides_drafts():
    repository = InMemoryReleaseRepository()
    published = make_release("Publiée")
    published.publish()
    await repository.save(published)
    await repository.save(make_release("Brouillon"))

    result = await ListReleases(repository).execute_published()

    assert [release.title for release in result] == ["Publiée"]


async def test_replace_release_tracks():
    repository = InMemoryReleaseRepository()
    release = await repository.save(make_release())

    result = await ReplaceReleaseTracks(repository).execute(
        release.id,
        [
            TrackInput(title="Un", duration_seconds=120),
            TrackInput(title="Deux", duration_seconds=240, isrc="FRXXX2600002"),
        ],
    )

    assert result is not None
    assert [(t.track_number, t.title) for t in result.tracks] == [
        (1, "Un"),
        (2, "Deux"),
    ]
    assert repository.releases[release.id].tracks[1].isrc == "FRXXX2600002"


async def test_replace_tracks_rejects_invalid_track():
    repository = InMemoryReleaseRepository()
    release = await repository.save(make_release())

    with pytest.raises(ValueError, match="durée"):
        await ReplaceReleaseTracks(repository).execute(
            release.id, [TrackInput(title="Un", duration_seconds=0)]
        )


async def test_replace_tracks_of_unknown_release_returns_none():
    result = await ReplaceReleaseTracks(InMemoryReleaseRepository()).execute(
        uuid4(), []
    )

    assert result is None
