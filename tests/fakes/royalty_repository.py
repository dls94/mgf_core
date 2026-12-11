from collections import defaultdict
from decimal import Decimal

from magnify_core.domain.models import (
    RoyaltyBucket,
    RoyaltyDimension,
    RoyaltyTotals,
)


class InMemoryRoyaltyRepository:
    def __init__(self, release_titles: dict[str, str] | None = None) -> None:
        self.lines = []
        self.imports = []
        self.rates = {}
        self.release_titles = release_titles or {}

    async def replace_report(self, lines, dates_inserted, record):
        kept = [
            line
            for line in self.lines
            if line.distributor != record.distributor
            or line.date_inserted not in dates_inserted
        ]
        record.replaced_line_count = len(self.lines) - len(kept)
        self.lines = kept + list(lines)
        self.imports.append(record)
        return record

    async def list_imports(self):
        return sorted(self.imports, key=lambda r: r.imported_at, reverse=True)

    def _eur(self, line):
        if line.earnings_eur is not None:
            return line.earnings_eur
        return self.rates[line.sale_month].to_eur(line.earnings_usd)

    async def totals(self, filters):
        lines = [line for line in self.lines if filters.matches(line)]
        months = [line.sale_month for line in lines]
        return RoyaltyTotals(
            quantity=sum(line.quantity for line in lines),
            earnings_usd=sum((line.earnings_usd for line in lines), Decimal(0)),
            earnings_eur=sum((self._eur(line) for line in lines), Decimal(0)),
            line_count=len(lines),
            first_month=min(months) if months else None,
            last_month=max(months) if months else None,
        )

    async def breakdown(self, dimension, filters, limit=None):
        groups = defaultdict(lambda: [None, 0, Decimal(0), Decimal(0)])
        for line in self.lines:
            if not filters.matches(line):
                continue
            key, label = self._key(dimension, line)
            group = groups[key]
            group[0] = label
            group[1] += line.quantity
            group[2] += line.earnings_usd
            group[3] += self._eur(line)
        buckets = [
            RoyaltyBucket(key, label, quantity, usd, eur)
            for key, (label, quantity, usd, eur) in groups.items()
        ]
        if dimension is RoyaltyDimension.MONTH:
            buckets.sort(key=lambda b: b.key)
        else:
            buckets.sort(key=lambda b: b.earnings_usd, reverse=True)
        return buckets[:limit] if limit else buckets

    def _key(self, dimension, line):
        match dimension:
            case RoyaltyDimension.MONTH:
                key = line.sale_month.strftime("%Y-%m")
                return key, key
            case RoyaltyDimension.ARTIST:
                return line.artist_name, line.artist_name
            case RoyaltyDimension.RELEASE:
                return line.upc, self.release_titles.get(line.upc, f"UPC {line.upc}")
            case RoyaltyDimension.TRACK:
                return line.isrc, line.title
            case RoyaltyDimension.STORE:
                return line.store, line.store
            case RoyaltyDimension.COUNTRY:
                return line.country, line.country
            case RoyaltyDimension.DISTRIBUTOR:
                return line.distributor, line.distributor

    async def list_lines(self, filters):
        return sorted(
            (line for line in self.lines if filters.matches(line)),
            key=lambda line: (line.sale_month, line.store),
        )

    async def get_exchange_rates(self):
        return dict(self.rates)

    async def save_exchange_rates(self, rates):
        for rate in rates:
            self.rates[rate.month] = rate


class FakeRateProvider:
    def __init__(self, rates=None, fail=False) -> None:
        self.rates = rates or {}
        self.fail = fail
        self.calls = []

    async def monthly_usd_per_eur(self, start, end):
        from magnify_core.domain.models import ExchangeRate

        self.calls.append((start, end))
        if self.fail:
            raise ConnectionError("BCE injoignable")
        return [
            ExchangeRate(month, Decimal(value))
            for month, value in self.rates.items()
            if start <= month <= end
        ]
