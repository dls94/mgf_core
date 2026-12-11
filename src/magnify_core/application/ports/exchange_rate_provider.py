from datetime import date
from typing import Protocol

from magnify_core.domain.models import ExchangeRate


class ExchangeRateProviderPort(Protocol):
    async def monthly_usd_per_eur(self, start: date, end: date) -> list[ExchangeRate]:
        """Taux moyens mensuels publiés entre `start` et `end` (mois inclus).
        Les mois pas encore publiés sont simplement absents.
        Lève une exception si la source est injoignable."""
        ...
