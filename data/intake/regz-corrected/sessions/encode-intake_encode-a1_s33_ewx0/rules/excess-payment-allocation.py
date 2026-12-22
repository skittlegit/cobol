from rulekit import Allowed, Rule, Var

from decimal import Decimal

ZERO = Decimal(0)
LETTERS = ("a", "b", "c")
NAMES = ("none", "balance_a", "balance_b", "balance_c")

# An allocation is {letter: (lowest, highest)}: the amounts a balance may get.
# The two differ only where the text leaves the split open.


def _share(pool, caps):
    """Split pool among balances whose order is left open."""
    total = sum(caps.values(), ZERO)
    return {
        k: (max(ZERO, min(cap, pool - (total - cap))), min(cap, pool))
        for k, cap in caps.items()
    }


def _in_order(pool, owed, groups):
    """Pay off each group of balances in turn; the order inside one is open."""
    result = {}
    for group in groups:
        caps = {k: owed[k] for k in group}
        result.update(_share(pool, caps))
        pool = max(ZERO, pool - sum(caps.values(), ZERO))
    return result


def _program_balance(x):
    """The balance under an unexpired deferred interest program, or None."""
    if x["deferred_interest_balance"] == "none":
        return None
    if x["cycle_position_before_expiration"] < 1:
        return None
    return x["deferred_interest_balance"][-1]


def _groups(x):
    """Balances in the order (a) and (b)(1)(i) require, equal rates together."""
    rates = {k: x[f"balance_{k}_apr"] for k in LETTERS}
    rest = list(LETTERS)
    groups = []
    program = _program_balance(x)
    if program is not None:
        rates[program] = ZERO  # ruling: treated as a zero-rate balance
        if x["cycle_position_before_expiration"] <= 2:
            groups.append([program])
            rest.remove(program)
    for rate in sorted({rates[k] for k in rest}, reverse=True):
        groups.append([k for k in rest if rates[k] == rate])
    return groups


def _as_requested(x, excess, owed, asked, remainder_open):
    """Honour the amounts asked for, as far as they fit, then the remainder."""
    taken = {k: min(asked[k], owed[k]) for k in LETTERS}
    total = sum(taken.values(), ZERO)
    if total >= excess:
        return _share(excess, taken)
    left = {k: owed[k] - taken[k] for k in LETTERS}
    if remainder_open:
        rest = _share(excess - total, left)
    else:
        rest = _in_order(excess - total, left, _groups(x))
    return {k: (taken[k] + rest[k][0], taken[k] + rest[k][1]) for k in LETTERS}


def _within(ranges):
    ranges = tuple(dict.fromkeys(ranges))
    text = " or ".join(
        f"= {low}" if low == high else f"from {low} to {high}" for low, high in ranges
    )
    return Allowed(lambda value: any(low <= value <= high for low, high in ranges), text)


def _reading(remainder_open):
    def read(x):
        if (
            not x["credit_card_account"]
            or not x["open_end_consumer_plan"]
            or x["home_secured"]
        ):
            return {}
        excess = x["payment_amount"] - x["required_minimum_payment"]
        if excess <= 0:
            return {}

        owed = {k: x[f"balance_{k}_amount"] for k in LETTERS}
        asked = {k: x[f"requested_to_balance_{k}"] for k in LETTERS}
        # The required order is always allowed: following a request is optional.
        options = [_in_order(excess, owed, _groups(x))]

        if x["consumer_requested_allocation"] and x["issuer_opts_to_follow_request"]:
            # (b)(1)(ii): any request, while a balance is in a program.
            if _program_balance(x) is not None and any(asked.values()):
                options.append(_as_requested(x, excess, owed, asked, remainder_open))
            # (b)(2): only the request for the secured balance.
            if x["secured_balance"] != "none":
                secured = x["secured_balance"][-1]
                only = {k: asked[k] if k == secured else ZERO for k in LETTERS}
                if only[secured] > 0:
                    options.append(_as_requested(x, excess, owed, only, False))

        # The text does not say where money beyond everything owed goes.
        spare = max(ZERO, excess - sum(owed.values(), ZERO))
        return {
            f"excess_to_balance_{k}": _within(
                [(option[k][0], option[k][1] + spare) for option in options]
            )
            for k in LETTERS
        }

    return read


def _valid(x):
    amounts = [
        "payment_amount",
        "required_minimum_payment",
        *(f"balance_{k}_amount" for k in LETTERS),
        *(f"balance_{k}_apr" for k in LETTERS),
        *(f"requested_to_balance_{k}" for k in LETTERS),
    ]
    if any(x[name] < 0 for name in amounts):
        return False
    if x["cycle_position_before_expiration"] < 0:
        return False
    if (
        x["deferred_interest_balance"] == "none"
        and x["cycle_position_before_expiration"] != 0
    ):
        return False
    # A zero amount means there is no such balance.
    for name in ("deferred_interest_balance", "secured_balance"):
        if x[name] != "none" and x[f"{x[name]}_amount"] == 0:
            return False
    if not x["consumer_requested_allocation"] and any(
        x[f"requested_to_balance_{k}"] for k in LETTERS
    ):
        return False
    return True


def _case(**changes):
    """Rates run b, a, c; the excess is 200.00 unless changed."""
    x = {
        "credit_card_account": True,
        "open_end_consumer_plan": True,
        "home_secured": False,
        "payment_amount": Decimal("250.00"),
        "required_minimum_payment": Decimal("50.00"),
        "balance_a_amount": Decimal("300.00"),
        "balance_a_apr": Decimal("15"),
        "balance_b_amount": Decimal("500.00"),
        "balance_b_apr": Decimal("25"),
        "balance_c_amount": Decimal("200.00"),
        "balance_c_apr": Decimal("5"),
        "deferred_interest_balance": "none",
        "cycle_position_before_expiration": 0,
        "secured_balance": "none",
        "consumer_requested_allocation": False,
        "issuer_opts_to_follow_request": False,
        "requested_to_balance_a": Decimal("0.00"),
        "requested_to_balance_b": Decimal("0.00"),
        "requested_to_balance_c": Decimal("0.00"),
    }
    for name, value in changes.items():
        if name not in x:
            raise KeyError(name)
        x[name] = Decimal(value) if isinstance(x[name], Decimal) else value
    return x


def _probes():
    cases = [
        _case(credit_card_account=False),
        _case(open_end_consumer_plan=False),
        _case(home_secured=True),
    ]
    # Around the minimum, and around paying off one, two and all balances.
    for edge in ("50.00", "550.00", "850.00", "1050.00"):
        for step in ("-0.01", "0.00", "0.01"):
            cases.append(_case(payment_amount=Decimal(edge) + Decimal(step)))
    cases.append(_case(payment_amount="1200.00"))
    # The order of two rates flips; equal rates leave the split open.
    for rate in ("24.99", "25", "25.01"):
        for payment in ("250.00", "650.00", "900.00"):
            cases.append(_case(balance_a_apr=rate, payment_amount=payment))
    # A missing balance.
    cases.append(_case(balance_b_amount="0.00"))
    cases.append(_case(balance_b_amount="0.00", payment_amount="450.00"))
    # Deferred interest: the last two cycles, the cycle before, and expiry.
    for name in NAMES[1:]:
        for position in (0, 1, 2, 3, 4):
            for payment in ("50.00", "250.00", "650.00", "900.00"):
                cases.append(
                    _case(
                        deferred_interest_balance=name,
                        cycle_position_before_expiration=position,
                        payment_amount=payment,
                    )
                )
    # The deferred balance is rated zero beside another zero-rate balance.
    for position in (2, 3):
        for rate in ("0", "0.01"):
            cases.append(
                _case(
                    deferred_interest_balance="balance_b",
                    cycle_position_before_expiration=position,
                    balance_c_apr=rate,
                    payment_amount="500.00",
                )
            )
    # Requests: every mix of program, security and issuer's choice.
    requests = (
        ("0.00", "0.00", "200.00"),  # all to the lowest rate
        ("0.00", "0.00", "199.99"),  # one cent short of the excess
        ("0.00", "0.00", "200.01"),  # one cent over the excess
        ("0.00", "0.00", "100.00"),  # part only
        ("100.00", "0.00", "100.00"),
        ("200.00", "0.00", "0.00"),
        ("0.00", "200.00", "0.00"),
        ("150.00", "0.00", "150.00"),  # more than the excess
    )
    programs = (("none", 0), ("balance_b", 0), ("balance_b", 2), ("balance_b", 3))
    for a, b, c in requests:
        for program, position in programs:
            for secured in ("none", "balance_c"):
                for follows in (False, True):
                    cases.append(
                        _case(
                            deferred_interest_balance=program,
                            cycle_position_before_expiration=position,
                            secured_balance=secured,
                            consumer_requested_allocation=True,
                            issuer_opts_to_follow_request=follows,
                            requested_to_balance_a=a,
                            requested_to_balance_b=b,
                            requested_to_balance_c=c,
                        )
                    )
    # Issuer willing, but no request; and a request beyond the balance owed.
    cases.append(_case(secured_balance="balance_c", issuer_opts_to_follow_request=True))
    cases.append(
        _case(
            secured_balance="balance_c",
            consumer_requested_allocation=True,
            issuer_opts_to_follow_request=True,
            requested_to_balance_c="300.00",
            payment_amount="350.00",
        )
    )
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="excess-payment-allocation",
        record="1026.53(a)#1",
        cite="12 CFR 1026.53(a) and (b)(1)(i)",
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
            Var("deferred_interest_balance", "enum", NAMES),
            Var("cycle_position_before_expiration", "int"),
            Var("secured_balance", "enum", NAMES),
            Var("consumer_requested_allocation", "bool"),
            Var("issuer_opts_to_follow_request", "bool"),
            Var("requested_to_balance_a", "amount"),
            Var("requested_to_balance_b", "amount"),
            Var("requested_to_balance_c", "amount"),
        ),
        outputs=("excess_to_balance_a", "excess_to_balance_b", "excess_to_balance_c"),
        readings={
            "what a followed request leaves over goes in the required order": _reading(
                remainder_open=False
            ),
            "what a followed (b)(1)(ii) request leaves over may go to any balance": _reading(
                remainder_open=True
            ),
        },
        probes=_probes,
        valid=_valid,
        marks={"cycle_position_before_expiration": (2,)},
        notes=(
            "Each output is checked on its own, so where the split is open (equal "
            "rates, or a request that may or may not be followed) the three amounts "
            "are not checked against each other. A named deferred interest balance "
            "with cycle position zero is read as a program that has expired."
        ),
    )
]
