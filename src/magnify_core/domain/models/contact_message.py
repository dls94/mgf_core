import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID, uuid4

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@dataclass
class ContactMessage:
    """Message envoyé depuis le formulaire de contact de la vitrine."""

    name: str
    email: str
    message: str
    subject: str | None = None
    id: UUID = field(default_factory=uuid4)
    is_read: bool = False
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        self.name = (self.name or "").strip()
        self.email = (self.email or "").strip()

        if not self.name:
            raise ValueError("Le nom est obligatoire.")

        if not EMAIL_PATTERN.match(self.email):
            raise ValueError("L'adresse email est invalide.")

        if not self.message or not self.message.strip():
            raise ValueError("Le message est obligatoire.")

        if self.subject is not None:
            self.subject = self.subject.strip() or None

    def mark_as_read(self) -> None:
        self.is_read = True
