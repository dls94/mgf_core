from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from uuid import UUID, uuid4


class UserRole(str, Enum):
    ADMIN = "ADMIN"
    ARTIST = "ARTIST"


@dataclass
class User:
    email: str
    password_hash: str
    role: UserRole = UserRole.ADMIN
    id: UUID = field(default_factory=uuid4)
    artist_id: UUID | None = None
    is_active: bool = True
    is_owner: bool = False
    created_at: datetime = field(
        default_factory=lambda: datetime.now(UTC)
    )

    def __post_init__(self) -> None:
        if not self.email or not self.email.strip():
            raise ValueError("L'email est obligatoire.")

        if "@" not in self.email:
            raise ValueError("L'email est invalide.")

        if not self.password_hash:
            raise ValueError("Le mot de passe hashé est obligatoire.")

        if self.role == UserRole.ARTIST and self.artist_id is None:
            raise ValueError("Un utilisateur ARTIST doit être associé à un artiste.")

        if self.is_owner and self.role != UserRole.ADMIN:
            raise ValueError("Le propriétaire doit être administrateur.")

    def deactivate(self) -> None:
        if not self.is_active:
            raise ValueError("L'utilisateur est déjà désactivé.")

        self.is_active = False

    def activate(self) -> None:
        if self.is_active:
            raise ValueError("L'utilisateur est déjà actif.")

        self.is_active = True