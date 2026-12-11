"""Lecture et écriture du rapport DistroKid « Excruciating detail » (CSV ou TSV)."""

import csv
import io
from collections.abc import Iterable
from datetime import date
from decimal import Decimal, InvalidOperation

from magnify_core.domain.models import RoyaltyLine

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


def parse_distrokid_report(content: str) -> list[RoyaltyLine]:
    content = content.lstrip("﻿")
    first_line = content.split("\n", 1)[0]
    delimiter = "\t" if first_line.count("\t") > first_line.count(",") else ","
    reader = csv.DictReader(io.StringIO(content), delimiter=delimiter)

    headers = [h.strip() for h in (reader.fieldnames or [])]
    missing = [column for column in _REQUIRED if column not in headers]
    if missing:
        raise RoyaltyReportError(
            "Ce fichier ne ressemble pas à un rapport DistroKid détaillé "
            f"(colonnes manquantes : {', '.join(missing)})."
        )
    reader.fieldnames = headers

    lines: list[RoyaltyLine] = []
    for number, row in enumerate(reader, start=2):
        if not any((value or "").strip() for value in row.values()):
            continue
        try:
            lines.append(_parse_row(row))
        except (ValueError, InvalidOperation) as error:
            raise RoyaltyReportError(f"Ligne {number} illisible : {error}") from error

    if not lines:
        raise RoyaltyReportError("Le rapport ne contient aucune ligne.")

    return lines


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


def _parse_month(value: str) -> date:
    try:
        year, month = value.split("-")[:2]
        return date(int(year), int(month), 1)
    except ValueError:
        raise ValueError(f"mois « {value} » invalide (Sale Month)") from None


def _decimal(value: str, column: str) -> Decimal:
    try:
        return Decimal(value)
    except InvalidOperation:
        raise ValueError(f"nombre « {value} » invalide ({column})") from None


def write_distrokid_report(lines: Iterable[RoyaltyLine]) -> str:
    """Réécrit des lignes au format DistroKid (réimportable)."""
    output = io.StringIO()
    writer = csv.writer(output, quoting=csv.QUOTE_ALL, lineterminator="\n")
    writer.writerow(COLUMNS)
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
            )
        )
    return output.getvalue()


def _plain(value: Decimal) -> str:
    return format(value, "f")
