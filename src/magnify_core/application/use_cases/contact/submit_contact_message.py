import logging

from magnify_core.application.ports.contact_message_repository import (
    ContactMessageRepositoryPort,
)
from magnify_core.application.ports.contact_notifier import ContactNotifierPort
from magnify_core.domain.models import ContactMessage

logger = logging.getLogger(__name__)


class SubmitContactMessage:
    def __init__(
        self,
        repository: ContactMessageRepositoryPort,
        notifier: ContactNotifierPort,
    ) -> None:
        self.repository = repository
        self.notifier = notifier

    async def execute(
        self,
        name: str,
        email: str,
        message: str,
        subject: str | None = None,
    ) -> ContactMessage:
        contact_message = ContactMessage(
            name=name,
            email=email,
            message=message,
            subject=subject,
        )

        saved = await self.repository.save(contact_message)

        # Le message est déjà enregistré : un échec de notification ne doit
        # pas le faire perdre ni renvoyer une erreur au visiteur.
        try:
            await self.notifier.notify(saved)
        except Exception:
            logger.exception(
                "Échec de la notification du message de contact %s", saved.id
            )

        return saved
