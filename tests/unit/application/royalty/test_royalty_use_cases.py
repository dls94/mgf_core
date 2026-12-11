from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from magnify_core.application.use_cases.royalty import (
    ExportRoyaltyLines,
    GetRoyaltyDashboard,
    ImportRoyaltyReport,
    ListRoyaltyImports,
    RefreshExchangeRates,
    RoyaltyReportError,
    parse_distrokid_report,
)
from magnify_core.domain.models import ExchangeRate, RoyaltyFilters
from tests.fakes.royalty_repository import FakeRateProvider, InMemoryRoyaltyRepository

HEADER = (
    "Date Inserted,Reporting Date,Sale Month,Store,Artist,Title,ISRC,UPC,Quantity,"
    "Team Percentage,Source Type,Country of Sale,"
    "Songwriter Royalties Withheld (USD),Earnings (USD),Recoup (USD)"
)
RATES = {date(2026, 9, 1): "1.25", date(2026, 10, 1): "1.10"}


def row(
    inserted="2026-11-27",
    month="2026-10",
    store="Spotify",
    artist="Roxy Olua",
    title="Éclat",
    isrc="ISRC1",
    upc="UPC1",
    qty=10,
    usd="1.10",
    country="FR",
):
    return (
        f"{inserted},{inserted},{month},{store},{artist},{title},{isrc},{upc},{qty},"
        f"100,Song,{country},0.00000,{usd},"
    )


def report(*rows):
    return "\n".join((HEADER, *rows)) + "\n"


def make(rates=RATES, **kwargs):
    repository = InMemoryRoyaltyRepository(**kwargs)
    provider = FakeRateProvider(rates)
    return repository, provider, ImportRoyaltyReport(repository, provider)


async def test_import_stores_lines_and_records_the_import():
    repository, _, use_case = make()
    user_id = uuid4()

    record = await use_case.execute(
        report(row(usd="1.10"), row(usd="2.20", country="US")), "results.csv", user_id
    )

    assert len(repository.lines) == 2
    assert record.line_count == 2
    assert record.replaced_line_count == 0
    assert record.total_earnings_usd == Decimal("3.30")
    assert record.imported_by == user_id
    assert record.first_date_inserted == date(2026, 11, 27)
    assert await ListRoyaltyImports(repository).execute() == [record]


async def test_reimporting_the_same_file_does_not_double_count():
    repository, _, use_case = make()
    content = report(row(), row())  # deux lignes identiques légitimes

    await use_case.execute(content, "a.csv")
    second = await use_case.execute(content, "a.csv")

    assert len(repository.lines) == 2
    assert second.replaced_line_count == 2


async def test_partial_report_only_replaces_its_insertion_dates():
    repository, _, use_case = make()
    await use_case.execute(
        report(row(inserted="2026-10-20", month="2026-09"), row(inserted="2026-11-27")),
        "full.csv",
    )

    await use_case.execute(report(row(inserted="2026-11-27", usd="5")), "nov.csv")

    assert sorted(line.earnings_usd for line in repository.lines) == [
        Decimal("1.10"),
        Decimal(5),
    ]


async def test_invalid_report_changes_nothing():
    repository, _, use_case = make()

    with pytest.raises(RoyaltyReportError):
        await use_case.execute("not,a,report\n", "x.csv")

    assert repository.lines == []
    assert repository.imports == []


async def test_import_fetches_missing_exchange_rates():
    repository, provider, use_case = make()

    await use_case.execute(report(row(month="2026-09"), row(month="2026-10")), "a.csv")

    assert provider.calls == [(date(2026, 6, 1), date(2026, 10, 1))]
    assert repository.rates[date(2026, 10, 1)].usd_per_eur == Decimal("1.10")


async def test_known_rates_are_not_fetched_again():
    _, provider, use_case = make()
    await use_case.execute(report(row()), "a.csv")

    await use_case.execute(report(row()), "a.csv")

    assert len(provider.calls) == 1


async def test_unpublished_month_uses_last_known_rate_as_estimate():
    repository, _, use_case = make()

    await use_case.execute(report(row(month="2026-11")), "a.csv")

    rate = repository.rates[date(2026, 11, 1)]
    assert rate.usd_per_eur == Decimal("1.10")
    assert rate.is_estimate


async def test_estimates_are_replaced_once_published():
    repository, provider, use_case = make()
    await use_case.execute(report(row(month="2026-11")), "a.csv")
    provider.rates[date(2026, 11, 1)] = "1.20"

    await use_case.execute(report(row(month="2026-10")), "b.csv")

    rate = repository.rates[date(2026, 11, 1)]
    assert rate.usd_per_eur == Decimal("1.20")
    assert not rate.is_estimate


async def test_import_fails_cleanly_when_rates_are_unreachable():
    repository = InMemoryRoyaltyRepository()
    use_case = ImportRoyaltyReport(repository, FakeRateProvider(fail=True))

    with pytest.raises(RoyaltyReportError, match="taux de change"):
        await use_case.execute(report(row()), "a.csv")

    assert repository.lines == []


async def test_unreachable_provider_keeps_existing_estimates():
    repository = InMemoryRoyaltyRepository()
    repository.rates[date(2026, 10, 1)] = ExchangeRate(
        date(2026, 10, 1), Decimal("1.1"), is_estimate=True
    )

    await RefreshExchangeRates(repository, FakeRateProvider(fail=True)).execute(
        {date(2026, 10, 1)}
    )

    assert repository.rates[date(2026, 10, 1)].is_estimate


async def test_dashboard_totals_and_breakdowns_in_usd_and_eur():
    repository, _, use_case = make(release_titles={"UPC1": "Éclat (album)"})
    await use_case.execute(
        report(
            row(month="2026-09", usd="2.50", qty=5),
            row(month="2026-10", usd="1.10", store="Deezer", country="BE"),
            row(artist="Paola Adams", title="TVM", isrc="ISRC2", upc="UPC2", usd="11"),
        ),
        "a.csv",
    )

    dashboard = await GetRoyaltyDashboard(repository).execute()

    assert dashboard.totals.quantity == 25
    assert dashboard.totals.earnings_usd == Decimal("14.60")
    assert dashboard.totals.earnings_eur == Decimal(2) + Decimal(1) + Decimal(10)
    assert dashboard.totals.first_month == date(2026, 9, 1)
    assert [b.key for b in dashboard.by_month] == ["2026-09", "2026-10"]
    assert [b.label for b in dashboard.by_artist] == ["Paola Adams", "Roxy Olua"]
    assert [b.label for b in dashboard.by_release] == ["UPC UPC2", "Éclat (album)"]
    assert dashboard.by_track[0].label == "TVM"
    assert dashboard.by_store[0].key == "Spotify"


async def test_dashboard_filters_by_artist_and_period():
    repository, _, use_case = make()
    await use_case.execute(
        report(
            row(month="2026-09", usd="2.50"),
            row(month="2026-10", usd="1.10"),
            row(artist="Paola Adams", usd="11"),
        ),
        "a.csv",
    )

    dashboard = await GetRoyaltyDashboard(repository).execute(
        RoyaltyFilters(artist_name="Roxy Olua", start_month=date(2026, 10, 15))
    )

    assert dashboard.totals.earnings_usd == Decimal("1.10")


async def test_dashboard_limits_rankings_but_not_months():
    repository, _, use_case = make()
    await use_case.execute(
        report(*(row(country=c) for c in ("FR", "BE", "US"))), "a.csv"
    )

    dashboard = await GetRoyaltyDashboard(repository).execute(limit=2)

    assert len(dashboard.by_country) == 2


def test_filters_reject_an_inverted_period():
    with pytest.raises(ValueError):
        RoyaltyFilters(start_month=date(2026, 10, 1), end_month=date(2026, 9, 1))


async def test_export_returns_filtered_lines_in_distrokid_format():
    repository, _, use_case = make()
    await use_case.execute(report(row(), row(artist="Paola Adams")), "a.csv")

    csv_text = await ExportRoyaltyLines(repository).execute(
        RoyaltyFilters(artist_name="Paola Adams")
    )

    [line] = parse_distrokid_report(csv_text)
    assert line.artist_name == "Paola Adams"


def test_exchange_rate_converts_dollars_to_euros():
    rate = ExchangeRate(date(2026, 10, 9), Decimal("1.25"))

    assert rate.month == date(2026, 10, 1)
    assert rate.to_eur(Decimal(5)) == Decimal(4)
    with pytest.raises(ValueError):
        ExchangeRate(date(2026, 10, 1), Decimal(0))


IMUSICIAN_HEADER = (
    '"Sales date","Statement date",Artist,"Release title",Barcode,Label,ISRC,'
    '"Track title","Track version",Shop,"Transaction type",Country,Quantity,'
    '"Revenue EUR"'
)


def im_row(
    sales="2026-09",
    statement="2026-10",
    barcode="4061798917303",
    shop="Spotify",
    country="Great Britain",
    eur="0.80",
    qty=4,
):
    return (
        f'{sales},{statement},"Roxy Olua","Na Longi",{barcode},"Magnify Music",'
        f'FR9W12103915,"Na Longi",,{shop},Stream,{country},{qty},{eur}'
    )


def im_report(*rows):
    return "\n".join((IMUSICIAN_HEADER, *rows)) + "\n"


async def test_imports_an_imusician_statement_in_euros():
    repository, _, use_case = make()

    record = await use_case.execute(
        im_report(im_row(), im_row(barcode="", shop="YouTube Content ID")), "im.csv"
    )

    assert record.distributor == "iMusician"
    line = repository.lines[0]
    assert line.distributor == "iMusician"
    assert line.country == "GB"
    assert line.earnings_eur == Decimal("0.80")
    assert line.earnings_usd == Decimal("1.0000")  # 0,80 € x 1,25 $/€ (sept.)
    assert line.date_inserted == date(2026, 10, 1)
    assert repository.lines[1].upc == "4061798917303"  # repris du même ISRC


async def test_imusician_and_distrokid_do_not_replace_each_other():
    repository, _, use_case = make()
    await use_case.execute(report(row(inserted="2026-10-01")), "dk.csv")

    await use_case.execute(im_report(im_row(statement="2026-10")), "im.csv")
    await use_case.execute(im_report(im_row(statement="2026-10")), "im.csv")

    assert sorted(line.distributor for line in repository.lines) == [
        "DistroKid",
        "iMusician",
    ]


async def test_dashboard_mixes_distributors_with_native_euros():
    repository, _, use_case = make()
    await use_case.execute(report(row(usd="1.10")), "dk.csv")  # 1 € en octobre
    await use_case.execute(im_report(im_row(eur="0.80")), "im.csv")

    dashboard = await GetRoyaltyDashboard(repository).execute()

    assert dashboard.totals.earnings_eur == Decimal("1.80")
    assert [b.key for b in dashboard.by_distributor] == ["DistroKid", "iMusician"]
    imusician = await GetRoyaltyDashboard(repository).execute(
        RoyaltyFilters(distributor="iMusician")
    )
    assert imusician.totals.earnings_eur == Decimal("0.80")


async def test_unknown_format_is_rejected():
    _, _, use_case = make()

    with pytest.raises(RoyaltyReportError, match="ni à un relevé de ventes iMusician"):
        await use_case.execute("a,b\n1,2\n", "x.csv")
