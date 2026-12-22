from rulekit import Rule, Var, at_most

from decimal import Decimal

METHODS = ("none", "oral", "written", "electronic")
CONSENT = ("not_given", "given", "given_then_revoked")
TIMING = ("before_assessment", "after_assessment")

INPUTS = (
    Var("credit_card_account", "bool"),
    Var("open_end_consumer_plan", "bool"),
    Var("home_secured", "bool"),
    Var("balance_before_transaction", "amount"),
    Var("transaction_amount", "amount"),
    Var("credit_limit", "amount"),
    Var("transaction_paid", "bool"),
    Var("opt_in_notice_method", "enum", METHODS),
    Var("opt_in_notice_segregated", "bool"),
    Var("opt_in_notice_describes_right", "bool"),
    Var("reasonable_opportunity_given", "bool"),
    Var("consumer_consent", "enum", CONSENT),
    Var("consent_confirmation_method", "enum", METHODS),
    Var("agreed_to_electronic_confirmation", "bool"),
    Var("revocation_notice_method", "enum", METHODS),
    Var("revocation_notice_timing", "enum", TIMING),
)


def _over_the_limit(x, only_crossing):
    if not x["transaction_paid"]:
        return False  # no extension of credit
    before = x["balance_before_transaction"]
    limit = x["credit_limit"]
    if before + x["transaction_amount"] <= limit:
        return False
    return before <= limit or not only_crossing


def _conditions_met(x, notice_after_assessment):
    notice = (
        x["opt_in_notice_method"] != "none"
        and x["opt_in_notice_segregated"]
        and x["opt_in_notice_describes_right"]
    )
    confirmation = x["consent_confirmation_method"] == "written" or (
        x["consent_confirmation_method"] == "electronic"
        and x["agreed_to_electronic_confirmation"]
    )
    revocation_notice = x["revocation_notice_method"] == "written" and (
        x["revocation_notice_timing"] == "after_assessment"
        or not notice_after_assessment
    )
    return (
        notice
        and x["reasonable_opportunity_given"]
        and x["consumer_consent"] == "given"
        and confirmation
        and revocation_notice
    )


def _reading(only_crossing, notice_after_assessment):
    """`only_crossing`: a transaction "causes" the balance to exceed the limit
    only if the balance was not over it already.
    `notice_after_assessment`: "following the assessment" says when the notice
    is given, rather than when the right to revoke can be used."""

    def reading(x):
        if (
            not x["credit_card_account"]
            or not x["open_end_consumer_plan"]
            or x["home_secured"]
        ):
            return {}
        if not _over_the_limit(x, only_crossing):
            return {}
        if _conditions_met(x, notice_after_assessment):
            return {}
        return {"over_limit_fee": at_most(Decimal("0"))}

    return reading


BASE = {
    "credit_card_account": True,
    "open_end_consumer_plan": True,
    "home_secured": False,
    "balance_before_transaction": Decimal("950.00"),
    "transaction_amount": Decimal("100.00"),
    "credit_limit": Decimal("1000.00"),
    "transaction_paid": True,
    "opt_in_notice_method": "written",
    "opt_in_notice_segregated": True,
    "opt_in_notice_describes_right": True,
    "reasonable_opportunity_given": True,
    "consumer_consent": "given",
    "consent_confirmation_method": "written",
    "agreed_to_electronic_confirmation": False,
    "revocation_notice_method": "written",
    "revocation_notice_timing": "after_assessment",
}

NO_CONSENT = {"consumer_consent": "not_given"}


def _probes():
    # Every condition met, then each one failing or met another way.
    changes = [
        {},
        {"opt_in_notice_segregated": False},
        {"opt_in_notice_describes_right": False},
        {"reasonable_opportunity_given": False},
    ]
    for method in METHODS:
        changes.append({"opt_in_notice_method": method})
        for agreed in (True, False):
            changes.append(
                {
                    "consent_confirmation_method": method,
                    "agreed_to_electronic_confirmation": agreed,
                }
            )
        for timing in TIMING:
            changes.append(
                {
                    "revocation_notice_method": method,
                    "revocation_notice_timing": timing,
                }
            )
    for consent in CONSENT:
        changes.append({"consumer_consent": consent})
    # Nothing done at all.
    changes.append(
        {
            "opt_in_notice_method": "none",
            "opt_in_notice_segregated": False,
            "opt_in_notice_describes_right": False,
            "reasonable_opportunity_given": False,
            "consumer_consent": "not_given",
            "consent_confirmation_method": "none",
            "revocation_notice_method": "none",
        }
    )
    # Scope, without consent so that the ban would bite.
    changes += [
        {**NO_CONSENT, "credit_card_account": False},
        {**NO_CONSENT, "open_end_consumer_plan": False},
        {**NO_CONSENT, "home_secured": True},
        {**NO_CONSENT, "transaction_paid": False},
    ]
    # The balance reaching and passing the limit.
    for amount in ("49.99", "50.00", "50.01"):
        changes.append({**NO_CONSENT, "transaction_amount": Decimal(amount)})
    # The balance at the limit, or over it, before the transaction.
    for before in ("999.99", "1000.00", "1000.01"):
        changes.append({**NO_CONSENT, "balance_before_transaction": Decimal(before)})
    return [{**BASE, **change} for change in changes]


def _valid(x):
    return x["transaction_amount"] > 0 and x["credit_limit"] >= 0


VERSIONS: list[Rule] = [
    Rule(
        id="over-limit-fee",
        record="1026.56(a)#1",
        cite="12 CFR 1026.56(a), (b)(1) and (b)(2)",
        effective="2026-12-18",
        inputs=INPUTS,
        outputs=("over_limit_fee",),
        readings={
            "any_transaction_ending_over_limit__revocation_notice_after_fee": (
                _reading(False, True)
            ),
            "any_transaction_ending_over_limit__revocation_notice_any_time": (
                _reading(False, False)
            ),
            "only_transaction_crossing_limit__revocation_notice_after_fee": (
                _reading(True, True)
            ),
            "only_transaction_crossing_limit__revocation_notice_any_time": (
                _reading(True, False)
            ),
        },
        probes=_probes,
        valid=_valid,
        source="primary",
        notes=(
            "Consent that has been revoked is not consent. 'In writing' does not "
            "include electronic notice, since (b)(1)(iv) sets the two apart. The "
            "reasonable opportunity in (b)(1)(ii) is one of the conditions that "
            "(b)(1) lists, so it is encoded though not listed as its own clause. "
            "A transaction the issuer did not pay is no extension of credit, and "
            "a fee for it is left unconstrained."
        ),
    )
]
