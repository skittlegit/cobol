from rulekit import Allowed, Rule, Var

from decimal import Decimal
from typing import Any

ZERO = Decimal("0")
BALANCES = ("balance_a", "balance_b", "balance_c")
BALANCE_CHOICES = ("none",) + BALANCES

INPUTS = (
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
    Var("deferred_interest_balance", "enum", BALANCE_CHOICES),
    Var("cycle_position_before_expiration", "int"),
    Var("secured_balance", "enum", BALANCE_CHOICES),
    Var("consumer_requested_allocation", "bool"),
    Var("issuer_opts_to_follow_request", "bool"),
    Var("requested_to_balance_a", "amount"),
    Var("requested_to_balance_b", "amount"),
    Var("requested_to_balance_c", "amount"),
)
OUTPUTS = tuple(f"excess_to_{b}" for b in BALANCES)


def _owed(x: dict[str, Any]) -> dict[str, Decimal]:
    return {b: x[f"{b}_amount"] for b in BALANCES}


def _deferred(x: dict[str, Any]) -> str | None:
    """The balance in a deferred interest period that is still running."""
    name = x["deferred_interest_balance"]
    if name == "none" or x["cycle_position_before_expiration"] < 1:
        return None
    return name if x[f"{name}_amount"] > 0 else None


def _ordinary_layers(
    x: dict[str, Any], owed: dict[str, Decimal]
) -> list[dict[str, Decimal]]:
    """Groups of balances in the order (a) and (b)(1)(i) require. Balances in
    one group have the same rate, so the text sets no order between them."""
    deferred = _deferred(x)
    layers = []
    rest = list(BALANCES)
    if deferred is not None and x["cycle_position_before_expiration"] <= 2:
        layers.append({deferred: owed[deferred]})
        rest.remove(deferred)
    # During the period the deferred balance counts as having a rate of zero.
    rate = {b: ZERO if b == deferred else x[f"{b}_apr"] for b in rest}
    for apr in sorted(set(rate.values()), reverse=True):
        layers.append({b: owed[b] for b in rest if rate[b] == apr})
    return layers


def _spans(
    layers: list[dict[str, Decimal]], excess: Decimal
) -> dict[str, tuple[Decimal, Decimal]]:
    """Least and most each balance can receive when the groups are paid in
    turn and a group that cannot be paid in full is split in any way."""
    low = {b: ZERO for b in BALANCES}
    high = {b: ZERO for b in BALANCES}
    left = excess
    for layer in layers:
        total = sum(layer.values(), ZERO)
        for b, cap in layer.items():
            low[b] += max(ZERO, min(cap, left - (total - cap)))
            high[b] += min(cap, left)
        left = max(ZERO, left - total)
    # Money left once every balance is paid: the text does not say where it goes.
    return {b: (low[b], high[b] + left) for b in BALANCES}


def _within(spans: list[tuple[Decimal, Decimal]]) -> Allowed:
    distinct = tuple(dict.fromkeys(spans))
    text = " or ".join(
        f"= {low}" if low == high else f"from {low} to {high}"
        for low, high in distinct
    )
    return Allowed(
        lambda value: any(low <= value <= high for low, high in distinct), text
    )


def _requests_that_may_be_followed(x: dict[str, Any]) -> list[dict[str, Decimal]]:
    """What the issuer may allocate by request, no more than is owed on each."""
    if not (x["consumer_requested_allocation"] and x["issuer_opts_to_follow_request"]):
        return []
    owed = _owed(x)
    asked = {b: min(x[f"requested_to_{b}"], owed[b]) for b in BALANCES}
    requests = []
    if _deferred(x) is not None:  # (b)(1)(ii): among all the balances
        requests.append(asked)
    secured = x["secured_balance"]
    if secured != "none":  # (b)(2): to the secured balance only
        requests.append({secured: asked[secured]})
    return requests


def _highest_rate_first(x: dict[str, Any]) -> dict[str, Allowed]:
    if not (x["credit_card_account"] and x["open_end_consumer_plan"]):
        return {}
    if x["home_secured"]:
        return {}
    excess = x["payment_amount"] - x["required_minimum_payment"]
    if excess <= 0:
        return {}
    owed = _owed(x)
    # Following a request is the issuer's option, so the ordinary order is
    # always allowed too.
    outcomes = [_spans(_ordinary_layers(x, owed), excess)]
    for request in _requests_that_may_be_followed(x):
        still_owed = {b: owed[b] - request.get(b, ZERO) for b in BALANCES}
        layers = [request] + _ordinary_layers(x, still_owed)
        outcomes.append(_spans(layers, excess))
    return {f"excess_to_{b}": _within([o[b] for o in outcomes]) for b in BALANCES}


def _valid(x: dict[str, Any]) -> bool:
    asked = [x[f"requested_to_{b}"] for b in BALANCES]
    numbers = [x["payment_amount"], x["required_minimum_payment"], *asked]
    for b in BALANCES:
        numbers += [x[f"{b}_amount"], x[f"{b}_apr"]]
    if min(numbers) < 0 or x["cycle_position_before_expiration"] < 0:
        return False
    deferred = x["deferred_interest_balance"]
    if deferred == "none" and x["cycle_position_before_expiration"] != 0:
        return False
    for special in (deferred, x["secured_balance"]):
        if special != "none" and x[f"{special}_amount"] == 0:
            return False
    return x["consumer_requested_allocation"] == any(a > 0 for a in asked)


def _case(**changes: Any) -> dict[str, Any]:
    """Excess of 300.00; B (25%), then A (15%), then C (10%)."""
    x: dict[str, Any] = {
        "credit_card_account": True,
        "open_end_consumer_plan": True,
        "home_secured": False,
        "payment_amount": Decimal("400.00"),
        "required_minimum_payment": Decimal("100.00"),
        "balance_a_amount": Decimal("300.00"),
        "balance_a_apr": Decimal("15"),
        "balance_b_amount": Decimal("400.00"),
        "balance_b_apr": Decimal("25"),
        "balance_c_amount": Decimal("200.00"),
        "balance_c_apr": Decimal("10"),
        "deferred_interest_balance": "none",
        "cycle_position_before_expiration": 0,
        "secured_balance": "none",
        "consumer_requested_allocation": False,
        "issuer_opts_to_follow_request": False,
        "requested_to_balance_a": ZERO,
        "requested_to_balance_b": ZERO,
        "requested_to_balance_c": ZERO,
    }
    x.update(changes)
    return x


def _probes() -> list[dict[str, Any]]:
    cases = [
        _case(),
        _case(credit_card_account=False),
        _case(open_end_consumer_plan=False),
        _case(home_secured=True),
    ]
    # Around no excess, and around paying off B, then A, then C.
    for payment in (
        "99.99", "100.00", "100.01",
        "499.99", "500.00", "500.01",
        "799.99", "800.00", "800.01",
        "999.99", "1000.00", "1000.01",
    ):
        cases.append(_case(payment_amount=Decimal(payment)))
    # Around equal rates, with the excess below and above one balance.
    for apr in ("24.99", "25", "25.01"):
        for payment in ("400.00", "600.00", "900.00"):
            cases.append(
                _case(balance_a_apr=Decimal(apr), payment_amount=Decimal(payment))
            )
    cases.append(_case(balance_a_apr=Decimal("25"), balance_c_apr=Decimal("25")))
    # Only one or two balances.
    cases.append(_case(balance_c_amount=ZERO, balance_c_apr=ZERO))
    cases.append(_case(balance_b_amount=ZERO, balance_b_apr=ZERO))
    # Around the last two cycles, for each deferred balance; 0 is expired.
    for deferred in BALANCES:
        for position in (0, 1, 2, 3, 4):
            for payment in ("250.00", "400.00", "600.00", "900.00"):
                cases.append(
                    _case(
                        deferred_interest_balance=deferred,
                        cycle_position_before_expiration=position,
                        payment_amount=Decimal(payment),
                    )
                )
    # A deferred balance beside a balance whose own rate is zero, or just above.
    for apr in ("0", "0.01"):
        for position in (2, 3):
            cases.append(
                _case(
                    deferred_interest_balance="balance_b",
                    cycle_position_before_expiration=position,
                    balance_c_apr=Decimal(apr),
                    payment_amount=Decimal("600.00"),
                )
            )
    # Requests: with no special balance, a deferred one, a secured one, both.
    specials: tuple[dict[str, Any], ...] = (
        {},
        {"deferred_interest_balance": "balance_a", "cycle_position_before_expiration": 0},
        {"deferred_interest_balance": "balance_a", "cycle_position_before_expiration": 2},
        {"deferred_interest_balance": "balance_a", "cycle_position_before_expiration": 3},
        {"secured_balance": "balance_c"},
        {
            "deferred_interest_balance": "balance_a",
            "cycle_position_before_expiration": 3,
            "secured_balance": "balance_c",
        },
    )
    # Amounts asked for A, B, C: the whole excess, part, too much, more than owed.
    requests = (
        ("100.00", "0", "200.00"),
        ("300.00", "0", "0"),
        ("0", "0", "150.00"),
        ("0", "0", "200.00"),
        ("0", "0", "200.01"),
        ("200.00", "0", "200.00"),
        ("0", "300.00", "0"),
    )
    for special in specials:
        for a, b, c in requests:
            for opts in (True, False):
                cases.append(
                    _case(
                        consumer_requested_allocation=True,
                        issuer_opts_to_follow_request=opts,
                        requested_to_balance_a=Decimal(a),
                        requested_to_balance_b=Decimal(b),
                        requested_to_balance_c=Decimal(c),
                        **special,
                    )
                )
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="excess-payment-allocation",
        record="1026.53(a)#1",
        cite="12 CFR 1026.53(a) and (b)(1)(i), with the options in (b)(1)(ii) and (b)(2)",
        effective="2026-12-18",
        inputs=INPUTS,
        outputs=OUTPUTS,
        readings={
            "highest rate first, equal rates in any split, "
            "and a followed request covers only the amounts asked for": _highest_rate_first,
        },
        probes=_probes,
        valid=_valid,
        marks={"cycle_position_before_expiration": (2,)},
        source="primary",
        notes=(
            "Each output is checked on its own. Where balances share a rate, or a "
            "request asks for more than the excess, each output has a range and "
            "their sum is not checked. Where a request may be followed, each output "
            "may match either the request or the ordinary order. Any excess beyond "
            "what is owed on all balances may go anywhere. The interface carries "
            "three balances, with at most one deferred and one secured."
        ),
    )
]
