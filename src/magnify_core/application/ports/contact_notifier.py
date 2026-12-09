from typing import Protocol

from magnify_core.domain.models import ContactMessage


class ContactNotifierPort(Protocol):
    """Prévient le label qu'un message de contact est arrivé (email, etc.)."""

    async def notify(self, message: ContactMessage) -> None:
        ...
