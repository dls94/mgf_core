from dataclasses import replace
from datetime import date
from decimal import Decimal
from uuid import UUID

from magnify_core.application.ports.exchange_rate_provider import (
    ExchangeRateProviderPort,
)
from magnify_core.application.ports.royalty_repository import RoyaltyRepositoryPort
from magnify_core.domain.models import (
    ExchangeRate,
    RoyaltyDashboard,
    RoyaltyDimension,
    RoyaltyFilters,
    RoyaltyImport,
)

from .distrokid_report import (
    RoyaltyReportError,
    parse_royalty_report,
    write_distrokid_report,
)

RATES_UNAVAILABLE = (
    "Impossible de récupérer les taux de change euro/dollar (BCE). "
    "Réessaie dans quelques minutes."
)


class ImportRoyaltyReport:
    """Importe un rapport DistroKid ou un relevé iMusician (reconnu tout seul).

    Anti-doublon, par distributeur : chaque « Date Inserted » (DistroKid) ou
    mois de relevé (iMusician) présent dans le fichier remplace toutes les
    lignes déjà importées avec cette date. On peut donc réimporter
    l'historique complet ou un seul mois sans compter deux fois."""

    def __init__(
        self,
        repository: RoyaltyRepositoryPort,
        rate_provider: ExchangeRateProviderPort,
    ) -> None:
        self.repository = repository
        self.rate_provider = rate_provider

    async def execute(
        self,
        content: str,
        filename: str,
        imported_by: UUID | None = None,
    ) -> RoyaltyImport:
        distributor, lines = parse_royalty_report(content)
        dates_inserted = {line.date_inserted for line in lines}

        await RefreshExchangeRates(self.repository, self.rate_provider).execute(
            {line.sale_month for line in lines}
        )

        if any(line.earnings_eur is not None for line in lines):
            rates = await self.repository.get_exchange_rates()
            lines = [
                replace(
                    line, earnings_usd=rates[line.sale_month].to_usd(line.earnings_eur)
                )
                if line.earnings_eur is not None
                else line
                for line in lines
            ]

        record = RoyaltyImport(
            filename=filename or "rapport.csv",
            line_count=len(lines),
            replaced_line_count=0,
            first_date_inserted=min(dates_inserted),
            last_date_inserted=max(dates_inserted),
            total_earnings_usd=sum((line.earnings_usd for line in lines), Decimal(0)),
            imported_by=imported_by,
            distributor=distributor,
        )
        return await self.repository.replace_report(lines, dates_inserted, record)


class RefreshExchangeRates:
    """S'assure qu'un taux existe pour chaque mois demandé.

    Les mois inconnus ou estimés sont redemandés à la BCE. Un mois pas encore
    publié reprend le dernier taux connu, marqué comme estimation."""

    def __init__(
        self,
        repository: RoyaltyRepositoryPort,
        rate_provider: ExchangeRateProviderPort,
    ) -> None:
        self.repository = repository
        self.rate_provider = rate_provider

    async def execute(self, months: set[date]) -> None:
        known = await self.repository.get_exchange_rates()
        months = {month.replace(day=1) for month in months}
        wanted = {m for m in months if m not in known} | {
            m for m, rate in known.items() if rate.is_estimate
        }
        if not wanted:
            return

        try:
            # On remonte quelques mois pour avoir un taux de repli si le dernier
            # mois n'est pas encore publié.
            fetched = await self.rate_provider.monthly_usd_per_eur(
                _months_before(min(wanted), _LOOKBACK_MONTHS), max(wanted)
            )
        except Exception as error:
            if any(m not in known for m in wanted):
                raise RoyaltyReportError(RATES_UNAVAILABLE) from error
            return  # on garde les estimations existantes

        rates = {m: r for m, r in known.items() if not r.is_estimate}
        rates.update({rate.month: rate for rate in fetched})

        to_save = [rate for rate in fetched if rate.month in wanted]
        for month in sorted(wanted - {rate.month for rate in fetched}):
            earlier = [m for m in rates if m < month]
            if earlier:
                source = rates[max(earlier)]
            elif rates:
                source = rates[min(rates)]
            elif month in known:
                continue
            else:
                raise RoyaltyReportError(RATES_UNAVAILABLE)
            to_save.append(ExchangeRate(month, source.usd_per_eur, is_estimate=True))

        if to_save:
            await self.repository.save_exchange_rates(to_save)


_LOOKBACK_MONTHS = 3


def _months_before(month: date, count: int) -> date:
    index = month.year * 12 + month.month - 1 - count
    return date(index // 12, index % 12 + 1, 1)


class ListRoyaltyImports:
    def __init__(self, repository: RoyaltyRepositoryPort) -> None:
        self.repository = repository

    async def execute(self) -> list[RoyaltyImport]:
        return await self.repository.list_imports()


class GetRoyaltyDashboard:
    def __init__(self, repository: RoyaltyRepositoryPort) -> None:
        self.repository = repository

    async def execute(
        self, filters: RoyaltyFilters | None = None, limit: int = 10
    ) -> RoyaltyDashboard:
        filters = filters or RoyaltyFilters()

        async def top(dimension: RoyaltyDimension):
            return await self.repository.breakdown(dimension, filters, limit)

        return RoyaltyDashboard(
            totals=await self.repository.totals(filters),
            by_month=await self.repository.breakdown(RoyaltyDimension.MONTH, filters),
            by_artist=await top(RoyaltyDimension.ARTIST),
            by_release=await top(RoyaltyDimension.RELEASE),
            by_track=await top(RoyaltyDimension.TRACK),
            by_store=await top(RoyaltyDimension.STORE),
            by_country=await top(RoyaltyDimension.COUNTRY),
            by_distributor=await top(RoyaltyDimension.DISTRIBUTOR),
        )


class ExportRoyaltyLines:
    """Export CSV au format DistroKid des lignes filtrées (ex. un artiste)."""

    def __init__(self, repository: RoyaltyRepositoryPort) -> None:
        self.repository = repository

    async def execute(self, filters: RoyaltyFilters | None = None) -> str:
        lines = await self.repository.list_lines(filters or RoyaltyFilters())
        return write_distrokid_report(lines)
