"""Lecture des rapports DistroKid « Excruciating detail » et des relevés iMusician."""

import csv
import io
from collections.abc import Iterable
from dataclasses import replace
from datetime import date
from decimal import Decimal, InvalidOperation

from magnify_core.domain.models import DISTROKID, IMUSICIAN, RoyaltyLine

from .country_codes import country_code

COLUMNS = (
    "Date Inserted",
    "Reporting Date",
    "Sale Month",
    "Store",
    "Artist",
    "Title",
    "ISRC",
    "UPC",
    "Quantity",
    "Team Percentage",
    "Source Type",
    "Country of Sale",
    "Songwriter Royalties Withheld (USD)",
    "Earnings (USD)",
    "Recoup (USD)",
)
EXPORT_COLUMNS = (*COLUMNS, "Distributor", "Earnings (EUR, native)")
_REQUIRED = (
    "Date Inserted",
    "Reporting Date",
    "Sale Month",
    "Store",
    "Artist",
    "Title",
    "ISRC",
    "UPC",
    "Quantity",
    "Country of Sale",
    "Earnings (USD)",
)


class RoyaltyReportError(ValueError):
    """Le fichier n'est pas un rapport DistroKid exploitable."""


_IMUSICIAN_REQUIRED = (
    "Sales date",
    "Statement date",
    "Artist",
    "ISRC",
    "Track title",
    "Shop",
    "Country",
    "Quantity",
    "Revenue EUR",
)


def _reader(content: str) -> tuple[csv.DictReader, list[str]]:
    content = content.lstrip("﻿")
    first_line = content.split("\n", 1)[0]
    counts = {sep: first_line.count(sep) for sep in (",", "\t", ";")}
    delimiter = max(counts, key=counts.get)
    reader = csv.DictReader(io.StringIO(content), delimiter=delimiter)
    headers = [h.strip() for h in (reader.fieldnames or [])]
    reader.fieldnames = headers
    return reader, headers


def detect_distributor(content: str) -> str:
    """DistroKid ou iMusician, d'après les colonnes du fichier."""
    _, headers = _reader(content)
    if all(column in headers for column in _IMUSICIAN_REQUIRED):
        return IMUSICIAN
    if all(column in headers for column in _REQUIRED):
        return DISTROKID
    raise RoyaltyReportError(
        "Ce fichier ne ressemble ni à un rapport DistroKid détaillé "
        "ni à un relevé de ventes iMusician."
    )


def parse_royalty_report(content: str) -> tuple[str, list[RoyaltyLine]]:
    """Reconnaît le distributeur et lit les lignes."""
    distributor = detect_distributor(content)
    if distributor == IMUSICIAN:
        return distributor, parse_imusician_report(content)
    return distributor, parse_distrokid_report(content)


def _read_rows(content: str, required, parse_row, name: str) -> list[RoyaltyLine]:
    reader, headers = _reader(content)
    missing = [column for column in required if column not in headers]
    if missing:
        raise RoyaltyReportError(
            f"Ce fichier ne ressemble pas à {name} "
            f"(colonnes manquantes : {', '.join(missing)})."
        )

    lines: list[RoyaltyLine] = []
    for number, row in enumerate(reader, start=2):
        if not any((value or "").strip() for value in row.values()):
            continue
        try:
            lines.append(parse_row(row))
        except (ValueError, InvalidOperation) as error:
            raise RoyaltyReportError(f"Ligne {number} illisible : {error}") from error

    if not lines:
        raise RoyaltyReportError("Le rapport ne contient aucune ligne.")

    return lines


def parse_distrokid_report(content: str) -> list[RoyaltyLine]:
    return _read_rows(content, _REQUIRED, _parse_row, "un rapport DistroKid détaillé")


def parse_imusician_report(content: str) -> list[RoyaltyLine]:
    """Relevé de ventes iMusician (montants en euros).

    Pas de « Date Inserted » : le mois de relevé (« Statement date ») sert de
    clé anti-doublon. Les lignes YouTube Content ID n'ont pas de code-barres :
    on reprend celui du même ISRC ailleurs dans le fichier."""
    lines = _read_rows(
        content, _IMUSICIAN_REQUIRED, _parse_imusician_row, "un relevé iMusician"
    )
    upc_by_isrc = {line.isrc: line.upc for line in lines if line.upc}
    return [
        line if line.upc else replace(line, upc=upc_by_isrc.get(line.isrc, ""))
        for line in lines
    ]


def _parse_imusician_row(row: dict[str, str]) -> RoyaltyLine:
    def text(column: str) -> str:
        return (row.get(column) or "").strip()

    statement = _parse_month(text("Statement date"), "Statement date")
    title = text("Track title")
    if text("Track version"):
        title = f"{title} ({text('Track version')})"
    return RoyaltyLine(
        date_inserted=statement,
        reporting_date=statement,
        sale_month=_parse_month(text("Sales date"), "Sales date"),
        store=text("Shop") or "Inconnu",
        artist_name=text("Artist") or "Inconnu",
        title=title,
        isrc=text("ISRC"),
        upc=text("Barcode"),
        quantity=int(Decimal(text("Quantity") or "0")),
        team_percentage=Decimal(100),
        source_type=text("Transaction type") or "Stream",
        country=country_code(text("Country")),
        earnings_usd=Decimal(0),  # calculé à l'import avec le taux BCE
        distributor=IMUSICIAN,
        earnings_eur=_decimal(text("Revenue EUR") or "0", "Revenue EUR"),
    )


def _parse_row(row: dict[str, str]) -> RoyaltyLine:
    def text(column: str) -> str:
        return (row.get(column) or "").strip()

    return RoyaltyLine(
        date_inserted=_parse_date(text("Date Inserted"), "Date Inserted"),
        reporting_date=_parse_date(text("Reporting Date"), "Reporting Date"),
        sale_month=_parse_month(text("Sale Month")),
        store=text("Store") or "Inconnu",
        artist_name=text("Artist") or "Inconnu",
        title=text("Title"),
        isrc=text("ISRC"),
        upc=text("UPC"),
        quantity=int(Decimal(text("Quantity") or "0")),
        team_percentage=_decimal(text("Team Percentage") or "100", "Team Percentage"),
        source_type=text("Source Type") or "Song",
        country=text("Country of Sale").upper() or "??",
        earnings_usd=_decimal(text("Earnings (USD)") or "0", "Earnings (USD)"),
    )


def _parse_date(value: str, column: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"date « {value} » invalide ({column})") from None


def _parse_month(value: str, column: str = "Sale Month") -> date:
    try:
        year, month = value.split("-")[:2]
        return date(int(year), int(month), 1)
    except ValueError:
        raise ValueError(f"mois « {value} » invalide ({column})") from None


def _decimal(value: str, column: str) -> Decimal:
    try:
        return Decimal(value)
    except InvalidOperation:
        raise ValueError(f"nombre « {value} » invalide ({column})") from None


def write_distrokid_report(lines: Iterable[RoyaltyLine]) -> str:
    """Réécrit des lignes au format DistroKid, plus le distributeur et les euros natifs."""
    output = io.StringIO()
    writer = csv.writer(output, quoting=csv.QUOTE_ALL, lineterminator="\n")
    writer.writerow(EXPORT_COLUMNS)
    for line in lines:
        writer.writerow(
            (
                line.date_inserted.isoformat(),
                line.reporting_date.isoformat(),
                line.sale_month.strftime("%Y-%m"),
                line.store,
                line.artist_name,
                line.title,
                line.isrc,
                line.upc,
                line.quantity,
                _plain(line.team_percentage),
                line.source_type,
                line.country,
                "0.00000",
                _plain(line.earnings_usd),
                "",
                line.distributor,
                "" if line.earnings_eur is None else _plain(line.earnings_eur),
            )
        )
    return output.getvalue()


def _plain(value: Decimal) -> str:
    return format(value, "f")
