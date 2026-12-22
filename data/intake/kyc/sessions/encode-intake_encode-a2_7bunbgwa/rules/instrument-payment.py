from rulekit import Rule, Var, exactly

from calendar import monthrange
from datetime import date, timedelta

MONTHS = 3
COVERED = ("bankers_cheque", "cheque", "draft", "pay_order")
NOT_COVERED = ("bill_of_exchange", "promissory_note")


def _last_day(start, first_day_counts):
    """Last day of the three calendar months from start. Where the last month
    has no day of the same number, the period ends with that month."""
    index = start.year * 12 + (start.month - 1) + MONTHS
    year, month = index // 12, index % 12 + 1
    month_length = monthrange(year, month)[1]
    if start.day > month_length:
        return date(year, month, month_length)
    same_day = date(year, month, start.day)
    return same_day - timedelta(days=1) if first_day_counts else same_day


def _reading(first_day_counts):
    def read(x):
        if x["instrument_type"] not in COVERED:
            return {}
        if x["presentation_date"] > _last_day(x["instrument_date"], first_day_counts):
            return {"payment_made": exactly(False)}
        return {}  # in time: the text does not itself require payment

    return read


def _probes():
    probes = []

    def add(kind, dated, presented):
        probes.append(
            {
                "instrument_type": kind,
                "instrument_date": dated,
                "presentation_date": presented,
            }
        )

    # Every type, on each side of the end of the period.
    dated = date(2025, 12, 15)
    for kind in COVERED + NOT_COVERED:
        add(kind, dated, dated)
        for offset in (-2, -1, 0, 1, 2):
            add(kind, dated, _last_day(dated, False) + timedelta(days=offset))
        add(kind, dated, date(2026, 12, 15))

    # Month ends, short months, a leap year, and periods that are not 90 days.
    for dated in (
        date(2025, 11, 28),
        date(2025, 11, 29),
        date(2025, 11, 30),
        date(2025, 12, 1),
        date(2025, 12, 31),
        date(2026, 1, 31),
        date(2026, 2, 28),
        date(2026, 7, 1),
        date(2027, 11, 29),
        date(2027, 11, 30),
    ):
        for offset in (-2, -1, 0, 1, 2):
            add("cheque", dated, _last_day(dated, False) + timedelta(days=offset))
        for days in (90, 91, 92, 93):
            add("cheque", dated, dated + timedelta(days=days))

    # Presented before the date it bears.
    add("cheque", date(2026, 1, 15), date(2026, 1, 14))
    return probes


VERSIONS: list[Rule] = [
    Rule(
        id="instrument-payment",
        record="67#1",
        cite=(
            "RBI (Commercial Banks - Know Your Customer) Directions, 2025, paragraph 67"
        ),
        effective="2025-11-28",
        inputs=(
            Var(
                "instrument_type",
                "enum",
                (
                    "bankers_cheque",
                    "bill_of_exchange",
                    "cheque",
                    "draft",
                    "pay_order",
                    "promissory_note",
                ),
            ),
            Var("instrument_date", "date"),
            Var("presentation_date", "date"),
        ),
        outputs=("payment_made",),
        readings={
            "three calendar months counted from the day after the instrument's date, "
            "the last day being in time": _reading(first_day_counts=False),
            "three calendar months counted with the instrument's date as the first day, "
            "the last day being in time": _reading(first_day_counts=True),
        },
        probes=_probes,
        source="primary",
        notes=(
            "Bills of exchange and promissory notes are not in the paragraph's list and "
            "are left unconstrained."
        ),
    )
]
