from datetime import date
from uuid import uuid4

import pytest

from magnify_core.application.use_cases.moment import (
    CreateMoment,
    DeleteMoment,
    GetMoment,
    ListMoments,
    PublishMoment,
    UnpublishMoment,
    UpdateMoment,
)
from magnify_core.domain.models import Moment
from tests.fakes.moment_repository import InMemoryMomentRepository

URL = "https://youtu.be/dQw4w9WgXcQ"


async def test_create_moment_saves_a_draft():
    repository = InMemoryMomentRepository()

    moment = await CreateMoment(repository).execute(
        guest_name="Jane",
        youtube_url=URL,
        title="Live",
        recorded_on=date(2026, 3, 1),
    )

    assert moment.id in repository.moments
    assert moment.is_published is False
    assert moment.recorded_on == date(2026, 3, 1)


async def test_create_moment_rejects_invalid_url():
    repository = InMemoryMomentRepository()

    with pytest.raises(ValueError):
        await CreateMoment(repository).execute(guest_name="Jane", youtube_url="x")

    assert repository.moments == {}


async def test_get_moment_returns_none_when_unknown():
    assert await GetMoment(InMemoryMomentRepository()).execute(uuid4()) is None


async def test_list_moments_admin_and_public():
    repository = InMemoryMomentRepository()
    old = Moment(guest_name="Ancien", youtube_url=URL, recorded_on=date(2025, 1, 1))
    new = Moment(guest_name="Récent", youtube_url=URL, recorded_on=date(2026, 1, 1))
    draft = Moment(guest_name="Brouillon", youtube_url=URL)
    old.publish()
    new.publish()
    for m in (old, new, draft):
        await repository.save(m)

    assert len(await ListMoments(repository).execute()) == 3
    assert await ListMoments(repository).execute_published() == [new, old]


async def test_update_moment():
    repository = InMemoryMomentRepository()
    moment = await repository.save(
        Moment(guest_name="Jane", youtube_url=URL, title="T")
    )

    updated = await UpdateMoment(repository).execute(
        moment.id, guest_name="John", clear={"title"}
    )

    assert updated.guest_name == "John"
    assert updated.title is None
    assert await UpdateMoment(repository).execute(uuid4(), guest_name="X") is None


async def test_publish_unpublish_and_delete_moment():
    repository = InMemoryMomentRepository()
    moment = await repository.save(Moment(guest_name="Jane", youtube_url=URL))

    assert (await PublishMoment(repository).execute(moment.id)).is_published is True
    assert (await UnpublishMoment(repository).execute(moment.id)).is_published is False
    assert await PublishMoment(repository).execute(uuid4()) is None
    assert await DeleteMoment(repository).execute(moment.id) is True
    assert await DeleteMoment(repository).execute(moment.id) is False
