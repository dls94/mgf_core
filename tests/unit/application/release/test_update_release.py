from datetime import date
from unittest.mock import AsyncMock
from uuid import uuid4

from magnify_core.application.ports import ArtistRepositoryPort
from magnify_core.application.use_cases.release.update_release import UpdateRelease
from magnify_core.domain.models import Release, ReleaseType
from tests.fakes.release_repository import InMemoryReleaseRepository


async def test_update_release_updates_release():
    repository = InMemoryReleaseRepository()

    release = Release(
        title="Original Title",
        artist_id=None,
        release_type=ReleaseType.SINGLE,
        release_date=date(2026, 9, 1),
        cover_url=None,
    )

    await repository.save(release)

    artist_repository = AsyncMock(spec=ArtistRepositoryPort)
    use_case = UpdateRelease(repository, artist_repository)

    result = await use_case.execute(
        release.id,
        title="Updated Title",
        release_type=ReleaseType.EP,
        release_date=date(2026, 10, 1),
        cover_url="https://example.com/cover.jpg",
        upc="123456789",
        spotify_url="https://open.spotify.com/album/test",
    )

    assert result is not None
    assert result.title == "Updated Title"
    assert result.release_type == ReleaseType.EP
    assert result.release_date == date(2026, 10, 1)
    assert result.cover_url == "https://example.com/cover.jpg"
    assert result.upc == "123456789"
    assert result.spotify_url == "https://open.spotify.com/album/test"


async def test_update_release_returns_none_when_release_does_not_exist():
    repository = InMemoryReleaseRepository()
    artist_repository = AsyncMock(spec=ArtistRepositoryPort)
    use_case = UpdateRelease(repository, artist_repository)

    result = await use_case.execute(
        release_id=uuid4(),
        title="Updated Title",
    )

    assert result is None



async def test_update_release_sets_smart_link():
    repository = InMemoryReleaseRepository()
    release = Release(
        title="TVM",
        release_type=ReleaseType.SINGLE,
        release_date=date(2025, 10, 31),
    )
    await repository.save(release)

    use_case = UpdateRelease(repository, AsyncMock(spec=ArtistRepositoryPort))

    result = await use_case.execute(
        release.id,
        smart_link_url="https://ampl.ink/paolaadams/release/tvm",
    )

    assert result is not None
    assert result.smart_link_url == "https://ampl.ink/paolaadams/release/tvm"
