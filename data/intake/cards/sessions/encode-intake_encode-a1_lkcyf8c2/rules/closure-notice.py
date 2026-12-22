from rulekit import Allowed, Rule, Var, exactly

from datetime import date, timedelta


def _between(first, last):
    return Allowed(lambda value: first <= value <= last, f"from {first} to {last}")


def _reading(days_after_closure):
    def read(x):
        if not x["account_closed"]:
            return {}
        closed = x["closure_date"]
        return {
            "notice_sent": exactly(True),
            "notice_date": _between(closed, closed + timedelta(days=days_after_closure)),
        }

    return read


def _probes():
    return [
        {"account_closed": closed, "closure_date": day}
        for closed in (True, False)
        for day in (
            date(2026, 3, 10),
            date(2026, 2, 28),
            date(2026, 3, 14),  # a Saturday
            date(2026, 12, 31),
        )
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="closure-notice",
        record="19#2",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 19"
        ),
        effective="2025-11-28",
        inputs=(Var("account_closed", "bool"), Var("closure_date", "date")),
        outputs=("notice_sent", "notice_date"),
        readings={
            "immediately means on the day of closure": _reading(0),
            "immediately means by the day after closure": _reading(1),
        },
        probes=_probes,
        source="primary",
        notes=(
            "The notice is to follow the closure, so one dated before it does not "
            "count. Where the card is not closed the text requires nothing."
        ),
    )
]
