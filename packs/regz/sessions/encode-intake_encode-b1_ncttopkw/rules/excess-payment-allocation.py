from rulekit import Allowed, Rule, Var

from decimal import Decimal

BALANCES = ("balance_a", "balance_b", "balance_c")
WHICH = ("none",) + BALANCES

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
    Var("deferred_interest_balance", "enum", WHICH),
    Var("cycle_position_before_expiration", "int"),
    Var("secured_balance", "enum", WHICH),
    Var("consumer_requested_allocation", "bool"),
    Var("issuer_opts_to_follow_request", "bool"),
    Var("requested_to_balance_a", "amount"),
    Var("requested_to_balance_b", "amount"),
    Var("requested_to_balance_c", "amount"),
)

ZERO = Decimal("0")


def _required_order(x):
    """The balances in the order they must be paid, as groups; balances with
    the same rate share a group, since the text does not order them."""
    first = []
    rest = list(BALANCES)
    deferred = x["deferred_interest_balance"]
    if deferred != "none" and x["cycle_position_before_expiration"] in (1, 2):
        first = [[deferred]]
        rest.remove(deferred)
    rates = sorted({x[f"{b}_apr"] for b in rest}, reverse=True)
    return first + [[b for b in rest if x[f"{b}_apr"] == rate] for rate in rates]


def _in_order(pool, owed, order):
    """(least, most) for each balance when `pool` is paid out in `order`."""
    spans = {}
    for group in order:
        total = sum((owed[b] for b in group), ZERO)
        paid = min(pool, total)
        for b in group:
            others = total - owed[b]
            spans[b] = (max(ZERO, paid - others), min(owed[b], paid))
        pool -= paid
    # Anything left when every balance is paid in full may be put anywhere.
    return {b: (least, most + pool) for b, (least, most) in spans.items()}


def _as_requested(pool, owed, order, asked):
    """(least, most) for each balance when the amounts in `asked` are followed
    and whatever the request does not cover is paid out in `order`."""
    wanted = {b: min(asked[b], owed[b]) for b in BALANCES}
    total = sum(wanted.values(), ZERO)
    if total > pool:  # more was asked for than there is to allocate
        return {
            b: (max(ZERO, pool - (total - wanted[b])), min(wanted[b], pool))
            for b in BALANCES
        }
    left = {b: owed[b] - wanted[b] for b in BALANCES}
    rest = _in_order(pool - total, left, order)
    return {b: (wanted[b] + rest[b][0], wanted[b] + rest[b][1]) for b in BALANCES}


def _within(spans):
    texts = []
    for least, most in spans:
        text = f"= {least}" if least == most else f"from {least} to {most}"
        if text not in texts:
            texts.append(text)
    return Allowed(
        lambda value: any(least <= value <= most for least, most in spans),
        " or ".join(texts),
    )


def _rate_order_with_request_options(x):
    if (
        not x["credit_card_account"]
        or not x["open_end_consumer_plan"]
        or x["home_secured"]
    ):
        return {}
    pool = x["payment_amount"] - x["required_minimum_payment"]
    if pool <= 0:
        return {}
    owed = {b: x[f"{b}_amount"] for b in BALANCES}
    order = _required_order(x)
    lawful = [_in_order(pool, owed, order)]
    if x["consumer_requested_allocation"] and x["issuer_opts_to_follow_request"]:
        asked = {b: x[f"requested_to_{b}"] for b in BALANCES}
        # (b)(1)(ii): any requested allocation, if a balance is under a
        # deferred interest or similar program.
        if x["deferred_interest_balance"] != "none":
            lawful.append(_as_requested(pool, owed, order, asked))
        # (b)(2): only what was requested for the secured balance.
        secured = x["secured_balance"]
        if secured != "none":
            asked_secured = {b: asked[b] if b == secured else ZERO for b in BALANCES}
            lawful.append(_as_requested(pool, owed, order, asked_secured))
    return {
        f"excess_to_{b}": _within([spans[b] for spans in lawful]) for b in BALANCES
    }


BASE = {
    "credit_card_account": True,
    "open_end_consumer_plan": True,
    "home_secured": False,
    "payment_amount": Decimal("250.00"),
    "required_minimum_payment": Decimal("50.00"),
    "balance_a_amount": Decimal("300.00"),
    "balance_a_apr": Decimal("12"),
    "balance_b_amount": Decimal("150.00"),
    "balance_b_apr": Decimal("24"),
    "balance_c_amount": Decimal("100.00"),
    "balance_c_apr": Decimal("18"),
    "deferred_interest_balance": "none",
    "cycle_position_before_expiration": 0,
    "secured_balance": "none",
    "consumer_requested_allocation": False,
    "issuer_opts_to_follow_request": False,
    "requested_to_balance_a": Decimal("0.00"),
    "requested_to_balance_b": Decimal("0.00"),
    "requested_to_balance_c": Decimal("0.00"),
}


def _probes():
    changes = [
        {},
        {"credit_card_account": False},
        {"open_end_consumer_plan": False},
        {"home_secured": True},
    ]
    # No excess, then an excess that just fails to fill, fills and overfills
    # each balance in turn (B 150, then C 100, then A 300).
    for payment in (
        "49.99", "50.00", "50.01",
        "199.99", "200.00", "200.01",
        "299.99", "300.00", "300.01",
        "599.99", "600.00", "600.01",
    ):
        changes.append({"payment_amount": Decimal(payment)})
    # Rates just below, at and just above another balance's rate.
    for rate in ("17.99", "18", "18.01", "23.99", "24", "24.01"):
        changes.append({"balance_a_apr": Decimal(rate)})
    changes.append(
        {
            "balance_a_apr": Decimal("18"),
            "balance_b_apr": Decimal("18"),
            "balance_c_apr": Decimal("18"),
        }
    )
    # No such balance.
    changes.append({"balance_b_amount": Decimal("0.00")})
    # Deferred interest: the last two cycles, and the one before them.
    for deferred in BALANCES:
        for position in (1, 2, 3, 4):
            changes.append(
                {
                    "deferred_interest_balance": deferred,
                    "cycle_position_before_expiration": position,
                }
            )
    # In the last two cycles, with something left after the deferred balance.
    for payment in ("349.99", "350.00", "350.01", "500.01"):
        changes.append(
            {
                "payment_amount": Decimal(payment),
                "deferred_interest_balance": "balance_a",
                "cycle_position_before_expiration": 2,
            }
        )
    # Requests: whether one was made, whether it is followed, and whether
    # there is a deferred interest or secured balance that lets it be.
    programs = [
        {},
        {
            "deferred_interest_balance": "balance_c",
            "cycle_position_before_expiration": 1,
        },
        {
            "deferred_interest_balance": "balance_c",
            "cycle_position_before_expiration": 2,
        },
        {
            "deferred_interest_balance": "balance_c",
            "cycle_position_before_expiration": 3,
        },
        {"secured_balance": "balance_a"},
        {"secured_balance": "balance_b"},
        {
            "deferred_interest_balance": "balance_c",
            "cycle_position_before_expiration": 2,
            "secured_balance": "balance_a",
        },
    ]
    requests = [
        ("200.00", "0.00", "0.00"),  # all of the excess to one balance
        ("120.00", "0.00", "80.00"),  # all of it, split
        ("60.00", "0.00", "0.00"),  # part of it
        ("200.01", "0.00", "0.00"),  # more than the excess
    ]
    for program in programs:
        for a, b, c in requests:
            for followed in (True, False):
                changes.append(
                    {
                        **program,
                        "consumer_requested_allocation": True,
                        "issuer_opts_to_follow_request": followed,
                        "requested_to_balance_a": Decimal(a),
                        "requested_to_balance_b": Decimal(b),
                        "requested_to_balance_c": Decimal(c),
                    }
                )
    return [{**BASE, **change} for change in changes]


def _valid(x):
    amounts = [x["payment_amount"], x["required_minimum_payment"]]
    amounts += [x[f"{b}_amount"] for b in BALANCES]
    amounts += [x[f"{b}_apr"] for b in BALANCES]
    requested = [x[f"requested_to_{b}"] for b in BALANCES]
    if any(amount < 0 for amount in amounts + requested):
        return False
    # A position is given exactly when a program is running.
    position = x["cycle_position_before_expiration"]
    if position < 0:
        return False
    if (x["deferred_interest_balance"] == "none") != (position == 0):
        return False
    # Requested amounts need a request.
    if not x["consumer_requested_allocation"] and any(r != 0 for r in requested):
        return False
    return True


VERSIONS: list[Rule] = [
    Rule(
        id="excess-payment-allocation",
        record="1026.53(a)#1",
        cite="12 CFR 1026.53(a) and (b)",
        effective="2026-12-18",
        inputs=INPUTS,
        outputs=tuple(f"excess_to_{b}" for b in BALANCES),
        readings={
            "required_order_unless_request_option_used": (
                _rate_order_with_request_options
            ),
        },
        probes=_probes,
        valid=_valid,
        source="primary",
        notes=(
            "Balances with the same rate may share an amount in any way. "
            "Following a request is an option, so the required order stays "
            "lawful when the issuer opts to follow one; what a request leaves "
            "uncovered goes in the required order. Each output is tested on its "
            "own, so where more than one split is lawful, a mix of two lawful "
            "splits is not caught. Without a deferred interest or secured "
            "balance, a request changes nothing."
        ),
    )
]
