from rulekit import Allowed, Rule, Var, exactly

from decimal import Decimal
from typing import Any

D = Decimal
ZERO = Decimal("0")
BALANCES = ("balance_a", "balance_b", "balance_c")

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
    Var("deferred_interest_balance", "enum", ("none",) + BALANCES),
    Var("cycle_position_before_expiration", "int"),
    Var("secured_balance", "enum", ("none",) + BALANCES),
    Var("consumer_requested_allocation", "bool"),
    Var("issuer_opts_to_follow_request", "bool"),
    Var("requested_to_balance_a", "amount"),
    Var("requested_to_balance_b", "amount"),
    Var("requested_to_balance_c", "amount"),
)
OUTPUTS = tuple(f"excess_to_{b}" for b in BALANCES)


def _covered(x: dict[str, Any]) -> bool:
    return (
        x["credit_card_account"]
        and x["open_end_consumer_plan"]
        and not x["home_secured"]
        and x["payment_amount"] > x["required_minimum_payment"]
    )


def _request(x: dict[str, Any]) -> dict[str, Decimal]:
    """The part of the consumer's request the issuer may and does follow."""
    if not (x["consumer_requested_allocation"] and x["issuer_opts_to_follow_request"]):
        return {}
    if x["deferred_interest_balance"] != "none":  # (b)(1)(ii): any balance
        names = BALANCES
    elif x["secured_balance"] != "none":  # (b)(2): only the secured balance
        names = (x["secured_balance"],)
    else:
        return {}
    caps = {b: min(x[f"requested_to_{b}"], x[f"{b}_amount"]) for b in names}
    return {b: cap for b, cap in caps.items() if cap > 0}


def _order(x: dict[str, Any], last_two_rule: bool) -> list[list[str]]:
    """Balances in the order they are to be paid; equal rates share a group."""
    deferred = x["deferred_interest_balance"]
    groups: list[list[str]] = []
    rest = list(BALANCES)
    if (
        last_two_rule
        and deferred != "none"
        and x["cycle_position_before_expiration"] in (1, 2)
    ):
        groups.append([deferred])
        rest.remove(deferred)
    rates = {b: ZERO if b == deferred else x[f"{b}_apr"] for b in rest}
    for rate in sorted(set(rates.values()), reverse=True):
        groups.append([b for b in rest if rates[b] == rate])
    return groups


def _between(low: Decimal, high: Decimal) -> Allowed:
    if low == high:
        return exactly(low)
    return Allowed(lambda value: low <= value <= high, f"from {low} to {high}")


def _allocate(
    x: dict[str, Any], request: dict[str, Decimal], order: list[list[str]]
) -> dict[str, Allowed]:
    """Pay the request, then the groups in order. The text does not say how to
    divide an amount too small for a whole group (equal rates, or a request for
    more than the excess), nor where an excess above all balances goes, so
    those give a range."""
    left = x["payment_amount"] - x["required_minimum_payment"]
    owed = {b: x[f"{b}_amount"] for b in BALANCES}
    low = {b: ZERO for b in BALANCES}
    high = {b: ZERO for b in BALANCES}
    steps: list[dict[str, Decimal] | list[str]] = [request, *order]
    for step in steps:
        caps = step if isinstance(step, dict) else {b: owed[b] for b in step}
        total = sum(caps.values(), ZERO)
        if left >= total:
            for b, cap in caps.items():
                low[b] += cap
                high[b] += cap
                owed[b] -= cap
            left -= total
        else:
            for b, cap in caps.items():
                low[b] += max(ZERO, left - (total - cap))
                high[b] += min(cap, left)
            left = ZERO
            break
    return {f"excess_to_{b}": _between(low[b], high[b] + left) for b in BALANCES}


def _request_then_last_two(x: dict[str, Any]) -> dict[str, Allowed]:
    if not _covered(x):
        return {}
    return _allocate(x, _request(x), _order(x, True))


def _request_then_general(x: dict[str, Any]) -> dict[str, Allowed]:
    if not _covered(x):
        return {}
    request = _request(x)
    return _allocate(x, request, _order(x, not request))


def _request_never_binds(x: dict[str, Any]) -> dict[str, Allowed]:
    if not _covered(x):
        return {}
    return _allocate(x, {}, _order(x, True))


def _valid(x: dict[str, Any]) -> bool:
    amounts = [
        x[name]
        for name in (v.name for v in INPUTS if v.kind in ("amount", "pct"))
    ]
    if any(a < 0 for a in amounts):
        return False
    position = x["cycle_position_before_expiration"]
    if position < 0:
        return False
    if (x["deferred_interest_balance"] == "none") != (position == 0):
        return False
    if not x["consumer_requested_allocation"] and any(
        x[f"requested_to_{b}"] != 0 for b in BALANCES
    ):
        return False
    return True


BASE: dict[str, Any] = {
    "credit_card_account": True,
    "open_end_consumer_plan": True,
    "home_secured": False,
    "payment_amount": D("300.00"),
    "required_minimum_payment": D("50.00"),
    "balance_a_amount": D("100.00"),
    "balance_a_apr": D("20"),
    "balance_b_amount": D("200.00"),
    "balance_b_apr": D("15"),
    "balance_c_amount": D("300.00"),
    "balance_c_apr": D("10"),
    "deferred_interest_balance": "none",
    "cycle_position_before_expiration": 0,
    "secured_balance": "none",
    "consumer_requested_allocation": False,
    "issuer_opts_to_follow_request": False,
    "requested_to_balance_a": D("0.00"),
    "requested_to_balance_b": D("0.00"),
    "requested_to_balance_c": D("0.00"),
}


def _probes() -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    def add(**changes: Any) -> None:
        out.append({**BASE, **changes})

    # Around the minimum, then around each point where a balance is paid off.
    for payment in (
        "49.99", "50.00", "50.01",
        "149.99", "150.00", "150.01",
        "300.00",
        "349.99", "350.00", "350.01",
        "649.99", "650.00", "650.01", "700.00",
    ):
        add(payment_amount=D(payment))

    # Scope.
    add(credit_card_account=False)
    add(open_end_consumer_plan=False)
    add(home_secured=True)

    # Order of rates: reversed, a hair apart, equal; and a missing balance.
    add(balance_a_apr=D("10"), balance_c_apr=D("20"))
    for apr in ("14.99", "15", "15.01"):
        for payment in ("120.00", "300.00", "350.00", "400.00"):
            add(balance_a_apr=D(apr), payment_amount=D(payment))
    add(balance_a_apr=D("15"), balance_c_apr=D("15"))
    add(balance_a_amount=D("0.00"))
    add(balance_b_amount=D("0.00"), balance_c_amount=D("0.00"))

    # Deferred interest: last two cycles and before, whatever the stated rate.
    for deferred in BALANCES:
        for position in (1, 2, 3, 4):
            for payment in ("120.00", "300.00", "500.00"):
                add(
                    deferred_interest_balance=deferred,
                    cycle_position_before_expiration=position,
                    payment_amount=D(payment),
                )
    for position in (2, 3):
        add(
            deferred_interest_balance="balance_a",
            cycle_position_before_expiration=position,
            balance_c_apr=D("0"),
            payment_amount=D("400.00"),
        )

    # Requests: followed or not, with a deferred, a secured, both or neither.
    for deferred, position in (
        ("none", 0),
        ("balance_a", 1),
        ("balance_a", 2),
        ("balance_a", 3),
        ("balance_c", 2),
        ("balance_c", 3),
    ):
        for secured in ("none", "balance_b", "balance_c"):
            for follow in (True, False):
                # Below, equal to and above the excess of 250; above a balance.
                for a, b, c in (
                    ("0.00", "0.00", "100.00"),
                    ("0.00", "50.00", "199.99"),
                    ("0.00", "50.00", "200.00"),
                    ("0.00", "50.00", "200.01"),
                    ("0.00", "0.00", "250.00"),
                    ("0.00", "200.01", "0.00"),
                    ("150.00", "0.00", "0.00"),
                ):
                    add(
                        deferred_interest_balance=deferred,
                        cycle_position_before_expiration=position,
                        secured_balance=secured,
                        consumer_requested_allocation=True,
                        issuer_opts_to_follow_request=follow,
                        requested_to_balance_a=D(a),
                        requested_to_balance_b=D(b),
                        requested_to_balance_c=D(c),
                    )
    add(secured_balance="balance_c")
    return out


VERSIONS: list[Rule] = [
    Rule(
        id="excess-payment-allocation",
        record="1026.53(a)#1",
        cite="12 CFR 1026.53(a), (b)(1)(i)",
        effective="2026-12-18",
        inputs=INPUTS,
        outputs=OUTPUTS,
        readings={
            "a followed request is paid first, and in the last two cycles what "
            "it leaves over goes first to the deferred interest balance": (
                _request_then_last_two
            ),
            "a followed request replaces the last-two-cycles rule, and what it "
            "leaves over goes by rate with the deferred interest balance at "
            "zero": _request_then_general,
            "following a request is only an option, so the allocation required "
            "without a request always complies": _request_never_binds,
        },
        probes=_probes,
        valid=_valid,
        source="primary",
        notes=(
            "Balances with equal rates may share an amount in any way. A "
            "request without a deferred interest balance can be followed only "
            "for the secured balance."
        ),
    )
]
