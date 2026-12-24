from rulekit import Allowed, Rule, Var, exactly

from decimal import Decimal

FORMS = ("model_form_g25a", "model_form_g25b", "substantially_similar", "other")
TOLERANCE = Decimal("0.125")  # one eighth of one percentage point, 1026.14(a)


def within_tolerance(rate):
    low, high = rate - TOLERANCE, rate + TOLERANCE
    return Allowed(lambda value: low <= value <= high, f"from {low} to {high}")


def annual_rate_within_an_eighth(x):
    if not x["rate_increase_possible"]:
        # The item does not apply, and (e)(1) bars information not specified.
        return {"rate_disclosed": exactly(False)}
    return {
        "rate_disclosed": exactly(True),
        "disclosed_rate": within_tolerance(x["increased_yearly_rate"]),
        "disclosed_rate_basis": exactly("annual"),
    }


def valid(x):
    # An increased rate is more than zero.
    return not x["rate_increase_possible"] or x["increased_yearly_rate"] > 0


def probes():
    out = []
    for form in FORMS:
        for possible, rate in (
            (True, "28.99"),
            (True, "29.99"),
            (True, "30"),
            # Rounded to a whole, tenth or quarter percent, these fall on, just
            # inside and just outside the tolerance.
            (True, "29.874"),
            (True, "29.875"),
            (True, "29.876"),
            (True, "30.124"),
            (True, "30.125"),
            (True, "30.126"),
            (True, "29.9884"),
            (True, "0.125"),
            (False, "0"),
            (False, "29.99"),
        ):
            out.append(
                {
                    "rate_increase_possible": possible,
                    "increased_yearly_rate": Decimal(rate),
                    "notice_form": form,
                }
            )
    return out


VERSIONS: list[Rule] = [
    Rule(
        id="initial-notice-rate-content",
        record="1026.56(e)(1)(ii)#1",
        cite="12 CFR 1026.56(e)(1)(ii), with the opening words of (e)(1) and 1026.14(a)",
        effective="2026-12-18",
        inputs=(
            Var("rate_increase_possible", "bool"),
            Var("increased_yearly_rate", "pct"),
            Var("notice_form", "enum", FORMS),
        ),
        outputs=("rate_disclosed", "disclosed_rate", "disclosed_rate_basis"),
        readings={
            "increased rate stated as an annual rate within one eighth of a point": annual_rate_within_an_eighth,
        },
        probes=probes,
        valid=valid,
        source="primary",
        notes=(
            "The form used does not change the outcome: the safe harbor in (e)(3) "
            "does not excuse a wrong figure (15 U.S.C. 1604(b))."
        ),
    )
]
