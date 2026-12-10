import re
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from urllib.parse import parse_qs, urlparse
from uuid import UUID, uuid4

GUEST_NAME_REQUIRED = "Le nom de l'artiste invité est obligatoire."
INVALID_YOUTUBE_URL = "Le lien YouTube n'est pas valide."

_VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
_YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com"}
_PATH_PREFIXES = ("live", "embed", "shorts", "v")
_CLEARABLE = {"title", "description", "recorded_on"}


def extract_youtube_video_id(url: str) -> str | None:
    """Renvoie l'identifiant de la vidéo YouTube, ou None si le lien n'en est pas un."""
    parsed = urlparse((url or "").strip())

    if parsed.scheme not in {"http", "https"}:
        return None

    host = (parsed.hostname or "").lower()
    candidate: str | None = None

    if host == "youtu.be":
        candidate = parsed.path.strip("/").split("/")[0]
    elif host in _YOUTUBE_HOSTS:
        parts = [part for part in parsed.path.split("/") if part]
        if parts == ["watch"]:
            candidate = parse_qs(parsed.query).get("v", [None])[0]
        elif len(parts) >= 2 and parts[0] in _PATH_PREFIXES:
            candidate = parts[1]

    if candidate and _VIDEO_ID.match(candidate):
        return candidate

    return None


@dataclass
class Moment:
    """Passage d'un artiste invité dans Magnify Moments (vidéo live sur YouTube)."""

    guest_name: str
    youtube_url: str
    id: UUID = field(default_factory=uuid4)
    title: str | None = None
    description: str | None = None
    recorded_on: date | None = None
    is_published: bool = False
    published_at: datetime | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        _ensure_guest_name(self.guest_name)
        _ensure_youtube_url(self.youtube_url)

    @property
    def youtube_video_id(self) -> str:
        video_id = extract_youtube_video_id(self.youtube_url)
        assert video_id is not None
        return video_id

    @property
    def thumbnail_url(self) -> str:
        return f"https://i.ytimg.com/vi/{self.youtube_video_id}/hqdefault.jpg"

    def publish(self) -> None:
        if self.is_published:
            raise ValueError("Le passage est déjà publié.")

        self.is_published = True
        self.published_at = datetime.now(UTC)

    def unpublish(self) -> None:
        if not self.is_published:
            raise ValueError("Le passage n'est pas publié.")

        self.is_published = False
        self.published_at = None

    def update_details(
        self,
        guest_name: str | None = None,
        youtube_url: str | None = None,
        title: str | None = None,
        description: str | None = None,
        recorded_on: date | None = None,
        clear: set[str] | frozenset[str] = frozenset(),
    ) -> None:
        """Met à jour les champs fournis ; `clear` vide les champs facultatifs."""
        unknown = set(clear) - _CLEARABLE
        if unknown:
            raise ValueError(f"Champs non effaçables : {', '.join(sorted(unknown))}")

        if guest_name is not None:
            _ensure_guest_name(guest_name)
        if youtube_url is not None:
            _ensure_youtube_url(youtube_url)

        if guest_name is not None:
            self.guest_name = guest_name
        if youtube_url is not None:
            self.youtube_url = youtube_url
        if title is not None:
            self.title = title
        if description is not None:
            self.description = description
        if recorded_on is not None:
            self.recorded_on = recorded_on

        for name in clear:
            setattr(self, name, None)


def _ensure_guest_name(value: str) -> None:
    if not value or not value.strip():
        raise ValueError(GUEST_NAME_REQUIRED)


def _ensure_youtube_url(value: str) -> None:
    if extract_youtube_video_id(value) is None:
        raise ValueError(INVALID_YOUTUBE_URL)
