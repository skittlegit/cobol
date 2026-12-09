"""PIC parsing, the data items of a program, and the text a run reads and writes."""

from __future__ import annotations

from decimal import Decimal

import pytest

from cobol_archaeologist.layout import Pic, decode, encode, fields, parse_pic

SOURCE = """\
       IDENTIFICATION DIVISION.
       PROGRAM-ID. T.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-INPUTS.
           05  WS-ELAPSED-DAYS       PIC 9(4) VALUE ZERO.
           05  WS-AMT                PIC S9(7)V99 VALUE ZERO.
       01  WS-RATE                   PIC V999 VALUE .030.
       01  WS-PACKED                 PIC 9(3)V99 COMP-3.
       01  WS-DATE.
           05  WS-YYYY               PIC 9(4) VALUE ZERO.
           05  WS-MM                 PIC 9(2) VALUE ZERO.
           05  WS-DD                 PIC 9(2) VALUE ZERO.
       01  WS-CODE PIC X(3) VALUE 'PSP'.
           88  ACCEPTED-OVD VALUES 'PSP' 'DLC'.
       01  WS-LINES.
           05  WS-LINE OCCURS 3 PIC X(5).
       PROCEDURE DIVISION.
           STOP RUN.
"""


@pytest.mark.parametrize(
    ("text", "pic"),
    [
        ("9(4)", Pic("9", 4, 0, False)),
        ("S9(7)V99", Pic("9", 9, 2, True)),
        ("9(3)V99", Pic("9", 5, 2, False)),
        ("V999", Pic("9", 3, 3, False)),
        ("99", Pic("9", 2, 0, False)),
        ("X(8)", Pic("X", 8, 0, False)),
        ("X", Pic("X", 1, 0, False)),
        ("S9(10)V99", Pic("9", 12, 2, True)),
        ("-ZZZ,ZZZ,ZZZ.ZZ", Pic("E", 15, 2, True)),
        ("Z(4)9", Pic("E", 5, 0, False)),
        ("ZZ,ZZ9.99CR", Pic("E", 11, 2, True)),
    ],
)
def test_parse_pic(text, pic):
    assert parse_pic(text) == pic


def test_fields_of_a_program():
    items = fields(SOURCE)
    assert items["WS-ELAPSED-DAYS"].pic == parse_pic("9(4)")
    assert items["WS-ELAPSED-DAYS"].line == 6
    assert items["WS-INPUTS"].pic is None and items["WS-INPUTS"].size == 13
    assert items["WS-DATE"].size == 8
    assert items["WS-PACKED"].usage == "COMP-3"
    assert items["WS-CODE"].conditions["ACCEPTED-OVD"] == ("PSP", "DLC")
    assert items["WS-LINES"].size == 15
    assert items["WS-RATE"].value == ".030"


@pytest.mark.parametrize(
    ("name", "value", "text"),
    [
        ("WS-ELAPSED-DAYS", 8, "8"),
        ("WS-ELAPSED-DAYS", 9999, "9999"),
        ("WS-AMT", Decimal("-3.25"), "-3.25"),
        ("WS-AMT", Decimal("1234567.5"), "1234567.5"),
        ("WS-CODE", "DL", "DL"),
        ("WS-DATE", "20270131", "20270131"),
    ],
)
def test_encode_for_accept(name, value, text):
    assert encode(fields(SOURCE)[name], value) == text


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("WS-ELAPSED-DAYS", 10000),  # too many digits
        ("WS-ELAPSED-DAYS", -1),  # unsigned
        ("WS-ELAPSED-DAYS", Decimal("1.5")),  # no decimals
        ("WS-AMT", Decimal("12345678.99")),  # ACCEPT would cut the text
        ("WS-CODE", "ABCD"),
        ("WS-DATE", "2027013"),  # a group must be filled exactly
    ],
)
def test_encode_refuses_what_accept_would_mangle(name, value):
    with pytest.raises(ValueError):
        encode(fields(SOURCE)[name], value)


@pytest.mark.parametrize(
    ("name", "text", "value"),
    [
        ("WS-ELAPSED-DAYS", "0008", Decimal(8)),
        ("WS-AMT", "000000325-", Decimal("-3.25")),
        ("WS-AMT", "000120000+", Decimal("1200.00")),
        ("WS-PACKED", "00150", Decimal("1.50")),
        ("WS-CODE", "PSP", "PSP"),
        ("WS-CODE", "DL ", "DL"),
    ],
)
def test_decode_display(name, text, value):
    assert decode(fields(SOURCE)[name], text) == value


def test_decode_rejects_non_numeric_text():
    with pytest.raises(ValueError):
        decode(fields(SOURCE)["WS-ELAPSED-DAYS"], "00X8")


def test_fields_from_copybooks_keep_their_own_file_and_line(tmp_path):
    (tmp_path / "CODES.cpy").write_text(
        "      * SHARED CODES\n"
        "       01  WS-OVD-CODE PIC X(3) VALUE 'PSP'.\n"
        "           88  ACCEPTED-OVD VALUES 'PSP' 'DLC'.\n"
    )
    source = SOURCE.replace(
        "       01  WS-LINES.", "           COPY CODES.\n       01  WS-LINES."
    )
    items = fields(source, [tmp_path])
    code = items["WS-OVD-CODE"]
    assert code.file.endswith("CODES.cpy") and code.line == 2
    assert code.conditions["ACCEPTED-OVD"] == ("PSP", "DLC")
    assert items["WS-LINES"].file == "" and items["WS-LINES"].line == 17


def test_numeric_edited_is_printed_not_read():
    items = fields(
        "       DATA DIVISION.\n       WORKING-STORAGE SECTION.\n"
        "       01  WS-SHOWN PIC -ZZZ,ZZ9.99.\n       PROCEDURE DIVISION.\n"
    )
    shown = items["WS-SHOWN"]
    assert shown.size == 11
    assert decode(shown, "  -1,234.50") == Decimal("-1234.50")
    assert decode(shown, "      12.00") == Decimal("12.00")
    with pytest.raises(ValueError):
        encode(shown, 5)
