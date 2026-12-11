from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID, uuid4

TITLE_REQUIRED = "Le titre de l'actualité est obligatoire."
CONTENT_REQUIRED = "Le contenu de l'actualité est obligatoire."


@dataclass
class News:
    """Actualité du label, affichée sur la vitrine une fois publiée."""

    title: str
    content: str
    id: UUID = field(default_factory=uuid4)
    cover_image_url: str | None = None
    link_url: str | None = None
    is_published: bool = False
    published_at: datetime | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        _ensure_not_blank(self.title, TITLE_REQUIRED)
        _ensure_not_blank(self.content, CONTENT_REQUIRED)

    def publish(self) -> None:
        if self.is_published:
            raise ValueError("L'actualité est déjà publiée.")

        self.is_published = True
        self.published_at = datetime.now(UTC)

    def unpublish(self) -> None:
        if not self.is_published:
            raise ValueError("L'actualité n'est pas publiée.")

        self.is_published = False
        self.published_at = None

    def update_content(
        self,
        title: str | None = None,
        content: str | None = None,
        cover_image_url: str | None = None,
        cover_image_url_provided: bool = False,
        link_url: str | None = None,
        link_url_provided: bool = False,
    ) -> None:
        if title is not None:
            _ensure_not_blank(title, TITLE_REQUIRED)
            self.title = title

        if content is not None:
            _ensure_not_blank(content, CONTENT_REQUIRED)
            self.content = content

        if cover_image_url_provided or cover_image_url is not None:
            self.cover_image_url = cover_image_url

        if link_url_provided or link_url is not None:
            self.link_url = link_url


def _ensure_not_blank(value: str, message: str) -> None:
    if not value or not value.strip():
        raise ValueError(message)
