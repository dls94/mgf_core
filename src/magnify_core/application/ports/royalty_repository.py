from collections.abc import Collection, Sequence
from datetime import date
from typing import Protocol

from magnify_core.domain.models import (
    ExchangeRate,
    RoyaltyBucket,
    RoyaltyDimension,
    RoyaltyFilters,
    RoyaltyImport,
    RoyaltyLine,
    RoyaltyTotals,
)


class RoyaltyRepositoryPort(Protocol):
    async def replace_report(
        self,
        lines: Sequence[RoyaltyLine],
        dates_inserted: Collection[date],
        record: RoyaltyImport,
    ) -> RoyaltyImport:
        """En une transaction : supprime les lignes du distributeur `record.distributor`
        dont la date d'insertion figure dans `dates_inserted`, insère `lines` et
        enregistre la trace d'import.
        Doit remplir `record.replaced_line_count` avec le nombre de lignes supprimées."""
        ...

    async def list_imports(self) -> list[RoyaltyImport]:
        """Historique des imports, plus récents d'abord."""
        ...

    async def totals(self, filters: RoyaltyFilters) -> RoyaltyTotals:
        """Totaux (écoutes, gains USD et EUR, période couverte) pour les filtres.
        Les euros : montant natif `earnings_eur` s'il existe, sinon dollars convertis
        avec le taux du mois de vente."""
        ...

    async def breakdown(
        self,
        dimension: RoyaltyDimension,
        filters: RoyaltyFilters,
        limit: int | None = None,
    ) -> list[RoyaltyBucket]:
        """Totaux groupés. Par mois : ordre chronologique ; sinon gains décroissants.
        Pour RELEASE, le libellé est le titre de la sortie du catalogue si l'UPC
        est connu, sinon « UPC <code> »."""
        ...

    async def list_lines(self, filters: RoyaltyFilters) -> list[RoyaltyLine]:
        """Lignes brutes (pour l'export), triées par mois puis plateforme."""
        ...

    async def get_exchange_rates(self) -> dict[date, ExchangeRate]:
        """Taux mensuels déjà connus, par mois (1er du mois)."""
        ...

    async def save_exchange_rates(self, rates: Sequence[ExchangeRate]) -> None:
        """Enregistre ou remplace les taux des mois donnés."""
        ...
