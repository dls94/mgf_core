from datetime import date
from uuid import uuid4

from magnify_core.application.use_cases.release import (
    FeatureRelease,
    GetFeaturedRelease,
    UnfeatureRelease,
)
from magnify_core.domain.models import Release, ReleaseType
from tests.fakes.release_repository import InMemoryReleaseRepository


def make_release(title: str) -> Release:
    return Release(
        title=title,
        release_type=ReleaseType.SINGLE,
        release_date=date(2026, 11, 1),
    )


async def test_no_featured_release_by_default():
    repository = InMemoryReleaseRepository()
    await repository.save(make_release("Echo"))

    assert await GetFeaturedRelease(repository).execute() is None


async def test_feature_release_makes_it_the_featured_one():
    repository = InMemoryReleaseRepository()
    release = await repository.save(make_release("Echo"))

    featured = await FeatureRelease(repository).execute(release.id)

    assert featured is not None and featured.is_featured is True
    assert await GetFeaturedRelease(repository).execute() == release


async def test_feature_release_replaces_previous_featured_one():
    repository = InMemoryReleaseRepository()
    previous = await repository.save(make_release("Ancienne"))
    new = await repository.save(make_release("Nouvelle"))
    await FeatureRelease(repository).execute(previous.id)

    await FeatureRelease(repository).execute(new.id)

    assert repository.releases[previous.id].is_featured is False
    assert repository.releases[new.id].is_featured is True
    assert (await GetFeaturedRelease(repository).execute()).id == new.id


async def test_feature_release_twice_keeps_it_featured():
    repository = InMemoryReleaseRepository()
    release = await repository.save(make_release("Echo"))
    await FeatureRelease(repository).execute(release.id)

    await FeatureRelease(repository).execute(release.id)

    assert repository.releases[release.id].is_featured is True


async def test_feature_unknown_release_returns_none():
    repository = InMemoryReleaseRepository()

    assert await FeatureRelease(repository).execute(uuid4()) is None


async def test_unfeature_release():
    repository = InMemoryReleaseRepository()
    release = await repository.save(make_release("Echo"))
    await FeatureRelease(repository).execute(release.id)

    result = await UnfeatureRelease(repository).execute(release.id)

    assert result is not None and result.is_featured is False
    assert await GetFeaturedRelease(repository).execute() is None


async def test_unfeature_unknown_release_returns_none():
    repository = InMemoryReleaseRepository()

    assert await UnfeatureRelease(repository).execute(uuid4()) is None
