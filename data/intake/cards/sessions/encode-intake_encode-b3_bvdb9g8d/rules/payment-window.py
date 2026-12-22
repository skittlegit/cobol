from rulekit import Rule, Var, at_least

from datetime import date, timedelta


def _reading(days_after_sending, agreement_binds):
    """The last day to pay is at least `days_after_sending` days after sending.
    For a card on which the entity is fully liable an agreed date takes the
    place of that floor (`agreement_binds`), or may only lower it."""

    def read(x):
        floor = x["statement_sent_date"] + timedelta(days=days_after_sending)
        agreed = x["agreed_due_date"]
        if x["entity_fully_liable"] and agreed is not None:
            floor = agreed if agreement_binds else min(agreed, floor)
        return {"payment_due_date": at_least(floor)}

    return read


def _probes():
    cases = []
    # An ordinary day, a fortnight across a month end, and a leap February.
    for sent in (date(2026, 1, 5), date(2026, 1, 25), date(2028, 2, 20)):
        for fully_liable in (True, False):
            for agreed_days in (7, 12, 13, 14, 15, 45):
                cases.append(
                    {
                        "statement_sent_date": sent,
                        "entity_fully_liable": fully_liable,
                        "agreed_due_date": sent + timedelta(days=agreed_days),
                    }
                )
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="payment-window",
        record="24#1",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 24, read with paragraph 32"
        ),
        effective="2025-11-28",
        inputs=(
            Var("statement_sent_date", "date"),
            Var("entity_fully_liable", "bool"),
            Var("agreed_due_date", "date"),
        ),
        outputs=("payment_due_date",),
        readings={
            "fourteen days after the day of sending; an agreed date replaces the "
            "fortnight": _reading(14, True),
            "fourteen days after the day of sending; an agreed date may only shorten "
            "the fortnight": _reading(14, False),
            "fourteen days counting the day of sending; an agreed date replaces the "
            "fortnight": _reading(13, True),
            "fourteen days counting the day of sending; an agreed date may only "
            "shorten the fortnight": _reading(13, False),
        },
        probes=_probes,
        notes=(
            "Paragraph 32 lets the timeframe be 'as agreed' only where liability "
            "rests fully with the entity; an agreed date is ignored otherwise. A "
            "later due date is always allowed."
        ),
    )
]
