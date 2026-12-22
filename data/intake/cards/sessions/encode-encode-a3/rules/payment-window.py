"""The time a customer has to pay before interest starts."""

from datetime import date, timedelta

from rulekit import Rule, Var, at_least


def _reading(fortnight_offset):
    """The last day to pay is no earlier than the sending day plus this many
    days, unless an agreement with a fully liable entity sets an earlier one."""

    def reading(x):
        floor = x["statement_sent_date"] + timedelta(days=fortnight_offset)
        if x["entity_fully_liable"] and x["agreed_due_date"] is not None:
            floor = min(floor, x["agreed_due_date"])
        return {"payment_due_date": at_least(floor)}

    return reading


def _valid(x):
    agreed = x["agreed_due_date"]
    return agreed is None or agreed >= x["statement_sent_date"]


def _probes():
    cases = []
    for sent in (date(2026, 1, 5), date(2026, 2, 16), date(2026, 12, 20)):
        for entity in (True, False):
            for offset in (None, 0, 7, 12, 13, 14, 15, 30):
                agreed = None if offset is None else sent + timedelta(days=offset)
                cases.append(
                    {
                        "statement_sent_date": sent,
                        "entity_fully_liable": entity,
                        "agreed_due_date": agreed,
                    }
                )
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="payment-window",
        record="24#1",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 24, with paragraph 32"
        ),
        effective="2025-11-28",
        inputs=(
            Var("statement_sent_date", "date"),
            Var("entity_fully_liable", "bool"),
            Var("agreed_due_date", "date"),
        ),
        outputs=("payment_due_date",),
        readings={
            "14 days counted from the day after the statement is sent": _reading(14),
            "14 days counting the day the statement is sent as the first": (
                _reading(13)
            ),
        },
        probes=_probes,
        valid=_valid,
        source="primary",
        notes=(
            "Paragraph 32 lets the agreed timeframe replace the fortnight only "
            "where liability rests fully with the entity. It is a permission "
            "('may'), so a fortnight satisfies the text even if a longer time was "
            "agreed."
        ),
    )
]
