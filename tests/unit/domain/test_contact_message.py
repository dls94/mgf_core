import pytest

from magnify_core.domain.models import ContactMessage


def make_message(**kwargs) -> ContactMessage:
    defaults = {
        "name": "Alice",
        "email": "alice@example.com",
        "subject": "Booking",
        "message": "Bonjour, je souhaite booker un artiste.",
    }
    defaults.update(kwargs)
    return ContactMessage(**defaults)


def test_contact_message_is_unread_by_default():
    message = make_message()

    assert message.is_read is False
    assert message.created_at is not None


def test_contact_message_trims_fields():
    message = make_message(name="  Alice ", email=" alice@example.com ")

    assert message.name == "Alice"
    assert message.email == "alice@example.com"


@pytest.mark.parametrize("name", ["", "   "])
def test_contact_message_requires_name(name):
    with pytest.raises(ValueError, match="Le nom est obligatoire."):
        make_message(name=name)


@pytest.mark.parametrize("email", ["", "pas-un-email", "a@", "@b.fr"])
def test_contact_message_requires_valid_email(email):
    with pytest.raises(ValueError, match="L'adresse email est invalide."):
        make_message(email=email)


@pytest.mark.parametrize("text", ["", "   "])
def test_contact_message_requires_message(text):
    with pytest.raises(ValueError, match="Le message est obligatoire."):
        make_message(message=text)


def test_subject_is_optional():
    assert make_message(subject=None).subject is None


def test_mark_as_read():
    message = make_message()

    message.mark_as_read()

    assert message.is_read is True
