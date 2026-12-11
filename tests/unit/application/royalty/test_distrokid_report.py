from datetime import date
from decimal import Decimal

import pytest

from magnify_core.application.use_cases.royalty import (
    RoyaltyReportError,
    parse_distrokid_report,
    write_distrokid_report,
)

HEADER = (
    '"Date Inserted","Reporting Date","Sale Month","Store","Artist","Title","ISRC",'
    '"UPC","Quantity","Team Percentage","Source Type","Country of Sale",'
    '"Songwriter Royalties Withheld (USD)","Earnings (USD)","Recoup (USD)"'
)
ROW = (
    '"2026-11-27","2026-11-27","2026-10","Spotify","Roxy Olua","Éclat","FR9W12342515",'
    '"198027813915","12","100","Song","fr","0.00000","0.034500000000",'
)


def test_parses_a_distrokid_csv_line():
    [line] = parse_distrokid_report(HEADER + "\n" + ROW + "\n")

    assert line.date_inserted == date(2026, 11, 27)
    assert line.sale_month == date(2026, 10, 1)
    assert line.store == "Spotify"
    assert line.artist_name == "Roxy Olua"
    assert line.title == "Éclat"
    assert line.isrc == "FR9W12342515"
    assert line.upc == "198027813915"
    assert line.quantity == 12
    assert line.team_percentage == Decimal(100)
    assert line.country == "FR"
    assert line.earnings_usd == Decimal("0.034500000000")


def test_accepts_tsv_bom_and_negative_earnings():
    tsv = (HEADER + "\n" + ROW).replace('","', "\t").replace('"', "").replace(",", "\t")
    content = "\ufeff" + tsv.replace("0.034500000000", "-0.5") + "\n"

    [line] = parse_distrokid_report(content)

    assert line.earnings_usd == Decimal("-0.5")
    assert line.store == "Spotify"


def test_skips_blank_lines():
    lines = parse_distrokid_report(HEADER + "\n" + ROW + "\n\n" + ROW + "\n")

    assert len(lines) == 2


def test_rejects_a_file_without_distrokid_columns():
    with pytest.raises(RoyaltyReportError, match="colonnes manquantes"):
        parse_distrokid_report("a,b,c\n1,2,3\n")


def test_rejects_an_empty_report():
    with pytest.raises(RoyaltyReportError, match="aucune ligne"):
        parse_distrokid_report(HEADER + "\n")


def test_reports_the_line_number_of_a_bad_row():
    bad = ROW.replace('"2026-10"', '"octobre"')

    with pytest.raises(RoyaltyReportError, match="Ligne 3"):
        parse_distrokid_report(HEADER + "\n" + ROW + "\n" + bad + "\n")


def test_written_report_can_be_parsed_back():
    lines = parse_distrokid_report(HEADER + "\n" + ROW + "\n")

    assert parse_distrokid_report(write_distrokid_report(lines)) == lines


def test_country_names_become_iso_codes():
    from magnify_core.application.use_cases.royalty import country_code

    assert country_code("Great Britain") == "GB"
    assert country_code("Congo, The Democratic Republic Of The") == "CD"
    assert country_code("Côte d'Ivoire") == "CI"
    assert country_code("fr") == "FR"
    assert country_code("Atlantis") == "Atlantis"
