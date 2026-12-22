from rulekit import Allowed, Rule, Var, exactly

from decimal import Decimal

FORMS = ("model_form_g25a", "model_form_g25b", "substantially_similar", "other")
SAFE_HARBOR_FORMS = FORMS[:3]


def _rounded(rate):
    """The rate rounded to the nearest at two or more decimal places."""

    def test(value):
        if not isinstance(value, Decimal):
            return False
        places = max(2, -value.normalize().as_tuple().exponent)
        return abs(value - rate) <= Decimal(5).scaleb(-(places + 1))

    return Allowed(test, f"= {rate}, or that rounded to two or more decimals")


def _reading(form_is_enough, rate_allowed):
    def reading(x):
        if form_is_enough and x["notice_form"] in SAFE_HARBOR_FORMS:
            return {}
        if not x["rate_increase_possible"]:
            return {"rate_disclosed": exactly(False)}
        return {
            "rate_disclosed": exactly(True),
            "disclosed_rate": rate_allowed(x["increased_yearly_rate"]),
            "disclosed_rate_basis": exactly("annual"),
        }

    return reading


def _probes():
    cases = [
        (True, Decimal("0.01")),
        (True, Decimal("29.99")),
        (True, Decimal("29.9916")),  # rounds down at two decimals
        (True, Decimal("29.995")),  # halfway
        (True, Decimal("29.9971")),  # rounds up at two decimals
        (True, Decimal("30")),
        (False, Decimal("0")),
        (False, Decimal("29.99")),  # rate not read
    ]
    return [
        {
            "rate_increase_possible": possible,
            "increased_yearly_rate": rate,
            "notice_form": form,
        }
        for possible, rate in cases
        for form in FORMS
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="initial-notice-rate-content",
        record="1026.56(e)(1)(ii)#1",
        cite="12 CFR 1026.56(e)(1)(ii)",
        effective="2026-12-18",
        inputs=(
            Var("rate_increase_possible", "bool"),
            Var("increased_yearly_rate", "pct"),
            Var("notice_form", "enum", FORMS),
        ),
        outputs=("rate_disclosed", "disclosed_rate", "disclosed_rate_basis"),
        readings={
            "a model or similar form complies whatever is filled in; "
            "the annual rate is stated exactly": _reading(True, exactly),
            "a model or similar form complies whatever is filled in; "
            "the annual rate may be rounded to the nearest hundredth or finer": _reading(
                True, _rounded
            ),
            "a model or similar form complies only if filled in correctly; "
            "the annual rate is stated exactly": _reading(False, exactly),
            "a model or similar form complies only if filled in correctly; "
            "the annual rate may be rounded to the nearest hundredth or finer": _reading(
                False, _rounded
            ),
        },
        probes=_probes,
        # An increased rate is more than zero.
        valid=lambda x: not x["rate_increase_possible"]
        or x["increased_yearly_rate"] > 0,
        source="primary",
        notes=(
            "Stating an increased rate when none may be imposed fails under (e)(1): "
            "only applicable items are included and nothing else may be. "
            "Safe harbor: (e)(3)."
        ),
    )
]
