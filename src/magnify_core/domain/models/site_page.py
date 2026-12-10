import re
from dataclasses import dataclass, field
from datetime import UTC, datetime

INVALID_SLUG = "L'identifiant de la page n'est pas valide."
TITLE_REQUIRED = "Le titre de la page est obligatoire."

_SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


@dataclass
class SitePage:
    """Page de contenu éditable depuis le back-office (ex. présentation Magnify Moments)."""

    slug: str
    title: str
    body: str = ""
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        if not _SLUG.match(self.slug or ""):
            raise ValueError(INVALID_SLUG)
        _ensure_title(self.title)

    def update(self, title: str, body: str) -> None:
        _ensure_title(title)
        self.title = title
        self.body = body
        self.updated_at = datetime.now(UTC)


def _ensure_title(value: str) -> None:
    if not value or not value.strip():
        raise ValueError(TITLE_REQUIRED)
