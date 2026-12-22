from rulekit import Allowed, Reading, Rule, Var, at_most

from decimal import Decimal
from typing import Any

ZERO = Decimal("0")
METHODS = ("none", "oral", "written", "electronic")
CONSENT = ("not_given", "given", "given_then_revoked")
TIMING = ("before_assessment", "after_assessment")


def _reading(must_cross_limit: bool, notice_must_follow_fee: bool) -> Reading:
    def read(x: dict[str, Any]) -> dict[str, Allowed]:
        covered_account = (
            x["credit_card_account"]
            and x["open_end_consumer_plan"]
            and not x["home_secured"]
        )
        before = x["balance_before_transaction"]
        limit = x["credit_limit"]
        over_limit = x["transaction_paid"] and before + x["transaction_amount"] > limit
        if must_cross_limit:
            over_limit = over_limit and before <= limit
        if not (covered_account and over_limit):
            return {}

        noticed = (
            x["opt_in_notice_method"] != "none"
            and x["opt_in_notice_segregated"]
            and x["opt_in_notice_describes_right"]
        )
        confirmed = x["consent_confirmation_method"] == "written" or (
            x["consent_confirmation_method"] == "electronic"
            and x["agreed_to_electronic_confirmation"]
        )
        told_of_revocation = x["revocation_notice_method"] == "written" and (
            not notice_must_follow_fee
            or x["revocation_notice_timing"] == "after_assessment"
        )
        if (
            noticed
            and x["reasonable_opportunity_given"]
            and x["consumer_consent"] == "given"
            and confirmed
            and told_of_revocation
        ):
            return {}
        return {"over_limit_fee": at_most(ZERO)}

    return read


BASE: dict[str, Any] = {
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


def _case(**changes: Any) -> dict[str, Any]:
    return {**BASE, **changes}


def _probes() -> list[dict[str, Any]]:
    # Every condition met, then one changed at a time.
    cases = [_case()]
    cases += [_case(opt_in_notice_method=method) for method in METHODS]
    cases += [
        _case(opt_in_notice_segregated=False),
        _case(opt_in_notice_describes_right=False),
        _case(reasonable_opportunity_given=False),
    ]
    cases += [_case(consumer_consent=consent) for consent in CONSENT]
    cases += [
        _case(consent_confirmation_method=method, agreed_to_electronic_confirmation=agreed)
        for method in METHODS
        for agreed in (True, False)
    ]
    cases += [
        _case(revocation_notice_method=method, revocation_notice_timing=timing)
        for method in METHODS
        for timing in TIMING
    ]
    # Without consent: which accounts and transactions are covered.
    no_consent = {
        "consumer_consent": "not_given",
        "consent_confirmation_method": "none",
        "revocation_notice_method": "none",
    }
    cases += [
        _case(**no_consent),
        _case(**no_consent, credit_card_account=False),
        _case(**no_consent, open_end_consumer_plan=False),
        _case(**no_consent, home_secured=True),
        _case(**no_consent, transaction_paid=False),
    ]
    # The balance after the transaction at the limit, and either side of it.
    cases += [
        _case(**no_consent, transaction_amount=Decimal(amount))
        for amount in ("49.99", "50.00", "50.01")
    ]
    # The balance before the transaction at the limit, and either side of it.
    cases += [
        _case(**no_consent, balance_before_transaction=Decimal(balance))
        for balance in ("999.99", "1000.00", "1000.01")
    ]
    return cases


def _valid(x: dict[str, Any]) -> bool:
    return x["transaction_amount"] >= 0 and x["credit_limit"] >= 0


VERSIONS: list[Rule] = [
    Rule(
        id="over-limit-fee",
        record="1026.56(a)#1",
        cite="12 CFR 1026.56(a), (b)(1) and (b)(2)",
        effective="2026-12-18",
        inputs=(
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
        ),
        outputs=("over_limit_fee",),
        readings={
            "any_transaction_ending_over_limit__revocation_notice_after_fee": _reading(
                must_cross_limit=False, notice_must_follow_fee=True
            ),
            "any_transaction_ending_over_limit__revocation_notice_at_any_time": _reading(
                must_cross_limit=False, notice_must_follow_fee=False
            ),
            "only_transaction_crossing_limit__revocation_notice_after_fee": _reading(
                must_cross_limit=True, notice_must_follow_fee=True
            ),
            "only_transaction_crossing_limit__revocation_notice_at_any_time": _reading(
                must_cross_limit=True, notice_must_follow_fee=False
            ),
        },
        probes=_probes,
        valid=_valid,
        source="primary",
        notes=(
            "Two phrases are read two ways each. 'Causes ... balance to exceed the "
            "credit limit' may or may not cover a transaction made when the balance "
            "is already over the limit. 'Following the assessment' may say when the "
            "notice is given, or when the consent may be revoked. An electronic "
            "revocation notice is not 'in writing': (b)(1)(iv) sets the two apart."
        ),
    )
]
