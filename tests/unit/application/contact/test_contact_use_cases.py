from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from magnify_core.application.use_cases.contact import (
    DeleteContactMessage,
    GetContactMessage,
    ListContactMessages,
    MarkContactMessageAsRead,
    SubmitContactMessage,
)
from magnify_core.domain.models import ContactMessage
from tests.fakes.contact_message_repository import (
    InMemoryContactMessageRepository,
    RecordingContactNotifier,
)


async def test_submit_contact_message_stores_and_notifies():
    repository = InMemoryContactMessageRepository()
    notifier = RecordingContactNotifier()

    message = await SubmitContactMessage(repository, notifier).execute(
        name="Alice",
        email="alice@example.com",
        subject="Booking",
        message="Bonjour !",
    )

    assert message.id in repository.messages
    assert notifier.notified == [message]


async def test_submit_contact_message_rejects_invalid_input():
    repository = InMemoryContactMessageRepository()
    notifier = RecordingContactNotifier()

    with pytest.raises(ValueError):
        await SubmitContactMessage(repository, notifier).execute(
            name="Alice", email="invalide", message="Bonjour"
        )

    assert repository.messages == {}
    assert notifier.notified == []


async def test_submit_contact_message_is_kept_when_notification_fails():
    repository = InMemoryContactMessageRepository()
    notifier = RecordingContactNotifier(fail=True)

    message = await SubmitContactMessage(repository, notifier).execute(
        name="Alice", email="alice@example.com", message="Bonjour"
    )

    assert message.id in repository.messages


async def test_list_contact_messages_most_recent_first():
    repository = InMemoryContactMessageRepository()
    older = ContactMessage(
        name="A",
        email="a@example.com",
        message="Ancien",
        created_at=datetime.now(UTC) - timedelta(days=1),
    )
    newer = ContactMessage(name="B", email="b@example.com", message="Récent")
    await repository.save(older)
    await repository.save(newer)

    result = await ListContactMessages(repository).execute()

    assert [item.message for item in result] == ["Récent", "Ancien"]


async def test_get_contact_message():
    repository = InMemoryContactMessageRepository()
    message = await repository.save(
        ContactMessage(name="A", email="a@example.com", message="Salut")
    )

    assert await GetContactMessage(repository).execute(message.id) == message
    assert await GetContactMessage(repository).execute(uuid4()) is None


async def test_mark_contact_message_as_read():
    repository = InMemoryContactMessageRepository()
    message = await repository.save(
        ContactMessage(name="A", email="a@example.com", message="Salut")
    )

    result = await MarkContactMessageAsRead(repository).execute(message.id)

    assert result is not None and result.is_read is True
    assert await MarkContactMessageAsRead(repository).execute(uuid4()) is None


async def test_delete_contact_message():
    repository = InMemoryContactMessageRepository()
    message = await repository.save(
        ContactMessage(name="A", email="a@example.com", message="Salut")
    )

    assert await DeleteContactMessage(repository).execute(message.id) is True
    assert await DeleteContactMessage(repository).execute(message.id) is False
