from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from magnify_core.application.use_cases.event import (
    ListEvents,
    PublishEvent,
    UnpublishEvent,
)
from magnify_core.domain.models import Event, EventType
from tests.fakes.event_repository import InMemoryEventRepository


def make_event(
    title: str = "Concert", *, days: int = 10, published: bool = False
) -> Event:
    event = Event(
        title=title,
        description="Description",
        event_type=EventType.CONCERT,
        event_date=datetime.now(UTC) + timedelta(days=days),
    )
    if published:
        event.publish()
    return event


async def test_publish_event():
    repository = InMemoryEventRepository()
    event = await repository.save(make_event())

    result = await PublishEvent(repository).execute(event.id)

    assert result is not None and result.is_published is True


async def test_publish_already_published_event_is_refused():
    repository = InMemoryEventRepository()
    event = await repository.save(make_event(published=True))

    with pytest.raises(ValueError, match="déjà publié"):
        await PublishEvent(repository).execute(event.id)


async def test_unpublish_event():
    repository = InMemoryEventRepository()
    event = await repository.save(make_event(published=True))

    result = await UnpublishEvent(repository).execute(event.id)

    assert result is not None and result.is_published is False


async def test_publication_of_unknown_event_returns_none():
    repository = InMemoryEventRepository()

    assert await PublishEvent(repository).execute(uuid4()) is None
    assert await UnpublishEvent(repository).execute(uuid4()) is None


async def test_list_published_events_hides_drafts():
    repository = InMemoryEventRepository()
    await repository.save(make_event("Publié", published=True))
    await repository.save(make_event("Brouillon"))

    result = await ListEvents(repository).execute_published()

    assert [event.title for event in result] == ["Publié"]


async def test_list_upcoming_published_events_hides_drafts_and_past_events():
    repository = InMemoryEventRepository()
    await repository.save(make_event("À venir", published=True))
    await repository.save(make_event("Passé", days=-10, published=True))
    await repository.save(make_event("Brouillon"))

    result = await ListEvents(repository).execute_upcoming_published()

    assert [event.title for event in result] == ["À venir"]
