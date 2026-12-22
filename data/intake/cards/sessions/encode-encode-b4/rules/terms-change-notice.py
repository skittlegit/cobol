from rulekit import Allowed, Rule, Var, exactly

from datetime import date, timedelta


def _none_or_by(last):
    return Allowed(
        lambda value: value is None or value <= last,
        f"on or before {last}",
    )


def _reading(days_before):
    def reading(x):
        if not x["terms_altered"]:
            return {}
        required = {"notice_given": exactly(True)}
        if x["change_effective_date"] is not None:
            last = x["change_effective_date"] - timedelta(days=days_before)
            required["notice_date"] = _none_or_by(last)
        return required

    return reading


def _probes():
    # The threshold is on the notice date, so the probes vary the day it is
    # counted back from: month ends, both sides of February, a year end.
    days = (
        date(2026, 1, 31),
        date(2026, 3, 1),
        date(2026, 3, 2),
        date(2026, 3, 31),
        date(2026, 5, 1),
        date(2027, 1, 1),
        date(2028, 2, 29),
        date(2028, 3, 1),
        date(2028, 3, 30),
    )
    cases = [{"terms_altered": True, "change_effective_date": day} for day in days]
    cases.append({"terms_altered": False, "change_effective_date": date(2026, 5, 1)})
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="terms-change-notice",
        record="79#1",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 79"
        ),
        effective="2025-11-28",
        inputs=(
            Var("terms_altered", "bool"),
            Var("change_effective_date", "date"),
        ),
        outputs=("notice_given", "notice_date"),
        readings={
            "the change may apply from the thirtieth day after the notice": _reading(30),
            "thirty full days must pass between the notice and the change": _reading(31),
        },
        probes=_probes,
        valid=lambda x: not x["terms_altered"] or x["change_effective_date"] is not None,
        source="primary",
        notes="Longer notice than thirty days is allowed.",
    )
]
