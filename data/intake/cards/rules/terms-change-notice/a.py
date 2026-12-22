from rulekit import Allowed, Rule, Var, exactly

from datetime import date, timedelta


def none_or_until(last):
    """Empty is allowed here: notice_given judges a missing notice."""
    return Allowed(lambda d: d is None or d <= last, f"empty or <= {last}")


def make_reading(days_before):
    def reading(x):
        if not x["terms_altered"]:
            return {}
        last = x["change_effective_date"] - timedelta(days=days_before)
        return {"notice_given": exactly(True), "notice_date": none_or_until(last)}

    return reading


def probes():
    out = []
    # 30 days back from these lands in the same month, across a month end,
    # across February in common and leap years, and across a year end
    for day in (
        date(2026, 5, 31),
        date(2026, 7, 1),
        date(2026, 8, 1),
        date(2027, 3, 1),
        date(2027, 3, 31),
        date(2028, 3, 1),
        date(2027, 1, 1),
        date(2027, 1, 31),
    ):
        out.append({"terms_altered": True, "change_effective_date": day})
    # terms not altered: the date is not used
    out.append({"terms_altered": False, "change_effective_date": date(2026, 7, 1)})
    return out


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
            "the change may apply from the 30th day after the notice": make_reading(30),
            "30 clear days lie between the notice and the change": make_reading(31),
        },
        probes=probes,
        valid=lambda x: (
            not x["terms_altered"] or x["change_effective_date"] is not None
        ),
        source="primary",
        notes=(
            "The text makes no exception for a change in the cardholder's favour. "
            "Longer notice, or notice where nothing changes, is allowed."
        ),
    )
]
