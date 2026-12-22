from rulekit import Allowed, Rule, Var

from decimal import Decimal
from typing import Any

ZERO = Decimal("0")
NAMES = ("balance_a", "balance_b", "balance_c")
CHOICES = ("none",) + NAMES

# For each balance, the least and the most it may receive; None is no maximum.
Range = tuple[Decimal, Decimal | None]


def _share(amount: Decimal, wanted: dict[str, Decimal]) -> dict[str, Range]:
    """Share an amount among balances that rank equally, in any split."""
    total = sum(wanted.values(), ZERO)
    return {
        name: (
            min(most, max(ZERO, amount - (total - most))),
            min(most, amount),
        )
        for name, most in wanted.items()
    }


def _by_rank(
    amount: Decimal, owed: dict[str, Decimal], apr: dict[str, Decimal], first: str | None
) -> dict[str, Range]:
    """Paragraph (a) order, after the balance to be paid first, if any."""
    if amount > sum(owed.values(), ZERO):
        # Every balance is paid off; the text does not place what is left over.
        return {name: (owed[name], None) for name in owed}
    tiers = [[first]] if first else []
    rest = [name for name in owed if name != first]
    for rate in sorted({apr[name] for name in rest}, reverse=True):
        tiers.append([name for name in rest if apr[name] == rate])
    ranges: dict[str, Range] = {}
    left = amount
    for tier in tiers:
        wanted = {name: owed[name] for name in tier}
        ranges.update(_share(left, wanted))
        left = max(ZERO, left - sum(wanted.values(), ZERO))
    return ranges


def _as_requested(
    amount: Decimal,
    owed: dict[str, Decimal],
    apr: dict[str, Decimal],
    first: str | None,
    asked: dict[str, Decimal],
) -> dict[str, Range]:
    """The request, with any part of the amount it leaves over in the usual order."""
    granted = {name: min(asked[name], owed[name]) for name in owed}
    total = sum(granted.values(), ZERO)
    if total >= amount:
        return _share(amount, granted)
    still_owed = {name: owed[name] - granted[name] for name in owed}
    rest = _by_rank(amount - total, still_owed, apr, first)
    return {
        name: (granted[name] + low, None if high is None else granted[name] + high)
        for name, (low, high) in rest.items()
    }


def _span(one: Range, other: Range) -> Range:
    high = None if one[1] is None or other[1] is None else max(one[1], other[1])
    return min(one[0], other[0]), high


def _within(*ranges: Range) -> Allowed:
    """A value inside any one of the ranges."""

    def test(value: Any) -> bool:
        return any(
            low <= value and (high is None or value <= high) for low, high in ranges
        )

    def describe(low: Decimal, high: Decimal | None) -> str:
        if high is None:
            return f">= {low}"
        return f"= {low}" if low == high else f"from {low} to {high}"

    texts = dict.fromkeys(describe(low, high) for low, high in ranges)
    return Allowed(test, " or ".join(texts))


def _allocation(x: dict[str, Any]) -> dict[str, Allowed]:
    if (
        not x["credit_card_account"]
        or not x["open_end_consumer_plan"]
        or x["home_secured"]
    ):
        return {}
    excess = x["payment_amount"] - x["required_minimum_payment"]
    if excess <= 0:
        return {}

    owed = {name: x[f"{name}_amount"] for name in NAMES}
    apr = {name: x[f"{name}_apr"] for name in NAMES}
    asked = {name: x[f"requested_to_{name}"] for name in NAMES}
    position = x["cycle_position_before_expiration"]
    deferred = x["deferred_interest_balance"]
    secured = x["secured_balance"]
    has_program = deferred != "none" and position >= 1

    # (b)(1)(i): the deferred interest balance comes first in the last two cycles.
    first = deferred if has_program and position <= 2 else None
    usual = _by_rank(excess, owed, apr, first)
    # Following a request is an option, so the usual allocation stays allowed.
    # With neither kind of balance, it applies whatever the consumer asked for.
    ways = [usual]

    if x["consumer_requested_allocation"] and x["issuer_opts_to_follow_request"]:
        if has_program:
            # (b)(1)(ii): the whole request may be followed.
            ways.append(_as_requested(excess, owed, apr, first, asked))
        if secured != "none":
            # (b)(2): only the part of the request for the secured balance, and
            # any amount up to it.
            for_secured = {
                name: asked[name] if name == secured else ZERO for name in NAMES
            }
            requested = _as_requested(excess, owed, apr, first, for_secured)
            ways.append({name: _span(usual[name], requested[name]) for name in NAMES})

    return {f"excess_to_{name}": _within(*(way[name] for way in ways)) for name in NAMES}


BASE: dict[str, Any] = {
    "credit_card_account": True,
    "open_end_consumer_plan": True,
    "home_secured": False,
    "payment_amount": Decimal("250.00"),
    "required_minimum_payment": Decimal("50.00"),
    "balance_a_amount": Decimal("300.00"),
    "balance_a_apr": Decimal("12"),
    "balance_b_amount": Decimal("150.00"),
    "balance_b_apr": Decimal("24"),
    "balance_c_amount": Decimal("400.00"),
    "balance_c_apr": Decimal("18"),
    "deferred_interest_balance": "none",
    "cycle_position_before_expiration": 0,
    "secured_balance": "none",
    "consumer_requested_allocation": False,
    "issuer_opts_to_follow_request": False,
    "requested_to_balance_a": ZERO,
    "requested_to_balance_b": ZERO,
    "requested_to_balance_c": ZERO,
}


def _case(**changes: Any) -> dict[str, Any]:
    return {**BASE, **changes}


def _probes() -> list[dict[str, Any]]:
    cases = [
        _case(),
        _case(credit_card_account=False),
        _case(open_end_consumer_plan=False),
        _case(home_secured=True),
    ]
    # No excess and the first cent of it; then each balance just short of paid
    # off, paid off, and passed: B at 150, C at 550, A at 850 of excess.
    cases += [
        _case(payment_amount=Decimal(payment))
        for payment in (
            "49.99",
            "50.00",
            "50.01",
            "199.99",
            "200.00",
            "200.01",
            "599.99",
            "600.00",
            "600.01",
            "899.99",
            "900.00",
            "900.01",
        )
    ]
    # Rates just below, equal to and just above each other.
    cases += [_case(balance_c_apr=Decimal(rate)) for rate in ("23.99", "24", "24.01")]
    cases += [_case(balance_a_apr=Decimal(rate)) for rate in ("17.99", "18", "18.01")]
    cases.append(_case(balance_a_apr=Decimal("24"), balance_c_apr=Decimal("24")))
    cases.append(_case(balance_b_amount=ZERO))
    # The last two billing cycles of a deferred interest program.
    cases += [
        _case(
            deferred_interest_balance="balance_a",
            cycle_position_before_expiration=position,
            payment_amount=Decimal(payment),
        )
        for position in (1, 2, 3, 4)
        for payment in ("250.00", "350.00", "350.01")
    ]
    # A request, with and without the balances that let the issuer follow it.
    request = {
        "consumer_requested_allocation": True,
        "requested_to_balance_a": Decimal("120.00"),
        "requested_to_balance_c": Decimal("80.00"),
    }
    for follow in (True, False):
        cases += [
            _case(**request, issuer_opts_to_follow_request=follow),
            _case(
                **request,
                issuer_opts_to_follow_request=follow,
                secured_balance="balance_a",
            ),
            _case(
                **request,
                issuer_opts_to_follow_request=follow,
                secured_balance="balance_b",
            ),
        ]
        cases += [
            _case(
                **request,
                issuer_opts_to_follow_request=follow,
                deferred_interest_balance="balance_c",
                cycle_position_before_expiration=position,
            )
            for position in (1, 2, 3)
        ]
        cases.append(
            _case(
                **request,
                issuer_opts_to_follow_request=follow,
                deferred_interest_balance="balance_c",
                cycle_position_before_expiration=2,
                secured_balance="balance_a",
            )
        )
    # The secured balance asked to take less than, all of, and more than the excess.
    cases += [
        _case(
            secured_balance="balance_a",
            consumer_requested_allocation=True,
            issuer_opts_to_follow_request=True,
            requested_to_balance_a=Decimal(amount),
        )
        for amount in ("199.99", "200.00", "200.01")
    ]
    return cases


def _valid(x: dict[str, Any]) -> bool:
    asked = [x[f"requested_to_{name}"] for name in NAMES]
    amounts = [x[f"{name}_amount"] for name in NAMES] + asked
    amounts += [x["payment_amount"], x["required_minimum_payment"]]
    position = x["cycle_position_before_expiration"]
    return (
        all(amount >= 0 for amount in amounts)
        and position >= 0
        # A program is running exactly when there are cycles left to count.
        and (x["deferred_interest_balance"] == "none") == (position == 0)
        and (x["consumer_requested_allocation"] or not any(asked))
    )


VERSIONS: list[Rule] = [
    Rule(
        id="excess-payment-allocation",
        record="1026.53(a)#1",
        cite="12 CFR 1026.53(a) and (b)",
        effective="2026-12-18",
        inputs=(
            Var("credit_card_account", "bool"),
            Var("open_end_consumer_plan", "bool"),
            Var("home_secured", "bool"),
            Var("payment_amount", "amount"),
            Var("required_minimum_payment", "amount"),
            Var("balance_a_amount", "amount"),
            Var("balance_a_apr", "pct"),
            Var("balance_b_amount", "amount"),
            Var("balance_b_apr", "pct"),
            Var("balance_c_amount", "amount"),
            Var("balance_c_apr", "pct"),
            Var("deferred_interest_balance", "enum", CHOICES),
            Var("cycle_position_before_expiration", "int"),
            Var("secured_balance", "enum", CHOICES),
            Var("consumer_requested_allocation", "bool"),
            Var("issuer_opts_to_follow_request", "bool"),
            Var("requested_to_balance_a", "amount"),
            Var("requested_to_balance_b", "amount"),
            Var("requested_to_balance_c", "amount"),
        ),
        outputs=("excess_to_balance_a", "excess_to_balance_b", "excess_to_balance_c"),
        readings={
            "descending_apr_with_request_followed_only_as_paragraph_b_allows": _allocation
        },
        probes=_probes,
        valid=_valid,
        source="primary",
        notes=(
            "Balances with the same rate may share in any split, since the text "
            "does not rank them. Each output is tested alone, so a split that "
            "does not add up to the excess can pass."
        ),
    )
]
