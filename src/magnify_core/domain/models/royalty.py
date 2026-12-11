"""Revenus de distribution (rapports DistroKid) : lignes, imports et agrégats."""

from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from decimal import Decimal
from enum import Enum
from uuid import UUID, uuid4


@dataclass(frozen=True)
class RoyaltyLine:
    """Une ligne du rapport : un titre, un mois, une plateforme, un pays."""

    date_inserted: date
    reporting_date: date
    sale_month: date  # toujours le 1er du mois
    store: str
    artist_name: str
    title: str
    isrc: str
    upc: str
    quantity: int
    team_percentage: Decimal
    source_type: str
    country: str
    earnings_usd: Decimal
    distributor: str = "DistroKid"
    # Montant d'origine en euros quand le distributeur paie en euros (iMusician).
    # Sinon None : les euros se calculent avec le taux BCE du mois de vente.
    earnings_eur: Decimal | None = None


DISTROKID = "DistroKid"
IMUSICIAN = "iMusician"


@dataclass(frozen=True)
class ExchangeRate:
    """Taux de change moyen mensuel BCE : combien de dollars pour 1 euro.

    `is_estimate` : le taux du mois n'était pas encore publié, on a repris le
    dernier taux connu ; il sera remplacé au prochain import."""

    month: date
    usd_per_eur: Decimal
    is_estimate: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "month", self.month.replace(day=1))
        if self.usd_per_eur <= 0:
            raise ValueError("Le taux de change doit être positif.")

    def to_eur(self, amount_usd: Decimal) -> Decimal:
        return amount_usd / self.usd_per_eur

    def to_usd(self, amount_eur: Decimal) -> Decimal:
        return amount_eur * self.usd_per_eur


@dataclass
class RoyaltyImport:
    """Trace d'un import de rapport dans le back-office."""

    filename: str
    line_count: int
    replaced_line_count: int
    first_date_inserted: date
    last_date_inserted: date
    total_earnings_usd: Decimal
    imported_by: UUID | None = None
    distributor: str = DISTROKID
    id: UUID = field(default_factory=uuid4)
    imported_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class RoyaltyDimension(str, Enum):
    MONTH = "month"
    ARTIST = "artist"
    RELEASE = "release"  # par UPC
    TRACK = "track"  # par ISRC
    STORE = "store"
    COUNTRY = "country"
    DISTRIBUTOR = "distributor"


@dataclass(frozen=True)
class RoyaltyFilters:
    start_month: date | None = None
    end_month: date | None = None
    artist_name: str | None = None
    upc: str | None = None
    isrc: str | None = None
    store: str | None = None
    country: str | None = None
    distributor: str | None = None

    def __post_init__(self) -> None:
        if self.start_month is not None:
            object.__setattr__(self, "start_month", self.start_month.replace(day=1))
        if self.end_month is not None:
            object.__setattr__(self, "end_month", self.end_month.replace(day=1))
        if self.start_month and self.end_month and self.start_month > self.end_month:
            raise ValueError("Le mois de début doit précéder le mois de fin.")

    def matches(self, line: RoyaltyLine) -> bool:
        return (
            (self.start_month is None or line.sale_month >= self.start_month)
            and (self.end_month is None or line.sale_month <= self.end_month)
            and (self.artist_name is None or line.artist_name == self.artist_name)
            and (self.upc is None or line.upc == self.upc)
            and (self.isrc is None or line.isrc == self.isrc)
            and (self.store is None or line.store == self.store)
            and (self.country is None or line.country == self.country)
            and (self.distributor is None or line.distributor == self.distributor)
        )


@dataclass(frozen=True)
class RoyaltyBucket:
    """Total d'un groupe (un mois, un artiste, une plateforme…)."""

    key: str
    label: str
    quantity: int
    earnings_usd: Decimal
    earnings_eur: Decimal


@dataclass(frozen=True)
class RoyaltyTotals:
    quantity: int
    earnings_usd: Decimal
    earnings_eur: Decimal
    line_count: int
    first_month: date | None
    last_month: date | None


@dataclass(frozen=True)
class RoyaltyDashboard:
    totals: RoyaltyTotals
    by_month: list[RoyaltyBucket]
    by_artist: list[RoyaltyBucket]
    by_release: list[RoyaltyBucket]
    by_track: list[RoyaltyBucket]
    by_store: list[RoyaltyBucket]
    by_country: list[RoyaltyBucket]
    by_distributor: list[RoyaltyBucket]
