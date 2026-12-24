from rulekit import Allowed, Rule, Var, exactly

from decimal import Decimal

ZERO = Decimal("0")
LETTERS = ("a", "b", "c")
CHOICES = ("none", "balance_a", "balance_b", "balance_c")


def between(low, high):
    if low == high:
        return exactly(low)
    return Allowed(lambda value: low <= value <= high, f"from {low} to {high}")


def letter_of(choice):
    """'balance_a' -> 'a'; 'none' -> None."""
    return None if choice == "none" else choice[-1]


def in_scope(x):
    return (
        x["credit_card_account"]
        and x["open_end_consumer_plan"]
        and not x["home_secured"]
        and x["payment_amount"] > x["required_minimum_payment"]
    )


def in_order(x, amount, owed):
    """Allocate `amount` over the balances `owed` in the order of paragraphs (a)
    and (b)(1)(i). Gives the lowest and highest part each balance may get.

    Balances with equal rates have no order between them in the text, so any
    split among them is allowed. What is left when every balance is paid in full
    is not governed, so it may be recorded against any balance."""
    deferred = letter_of(x["deferred_interest_balance"])
    rates = {n: x[f"balance_{n}_apr"] for n in LETTERS}
    groups = []
    rest = list(LETTERS)
    if deferred is not None:
        rates[deferred] = ZERO
        if 1 <= x["cycle_position_before_expiration"] <= 2:
            groups.append([deferred])
            rest.remove(deferred)
    for rate in sorted({rates[n] for n in rest}, reverse=True):
        groups.append([n for n in rest if rates[n] == rate])

    parts = {}
    left = amount
    for group in groups:
        total = sum((owed[n] for n in group), ZERO)
        taken = min(left, total)
        for n in group:
            others = total - owed[n]
            parts[n] = (max(ZERO, taken - others), min(owed[n], taken))
        left -= taken
    return {n: (low, high + left) for n, (low, high) in parts.items()}


def as_outputs(parts):
    return {f"excess_to_balance_{n}": between(*parts[n]) for n in LETTERS}


def general_order(x):
    if not in_scope(x):
        return {}
    excess = x["payment_amount"] - x["required_minimum_payment"]
    owed = {n: x[f"balance_{n}_amount"] for n in LETTERS}
    return as_outputs(in_order(x, excess, owed))


def request_that_may_be_followed(x):
    """The part of the consumer's request that paragraph (b) lets the issuer
    follow, no balance getting more than is owed on it."""
    if not (x["consumer_requested_allocation"] and x["issuer_opts_to_follow_request"]):
        return None
    if x["deferred_interest_balance"] != "none":  # (b)(1)(ii): among all balances
        covered = LETTERS
    elif x["secured_balance"] != "none":  # (b)(2): to the secured balance only
        covered = (letter_of(x["secured_balance"]),)
    else:
        return None
    return {
        n: min(x[f"requested_to_balance_{n}"], x[f"balance_{n}_amount"])
        if n in covered
        else ZERO
        for n in LETTERS
    }


def requested_order(x):
    if not in_scope(x):
        return {}
    request = request_that_may_be_followed(x)
    if request is None:
        return general_order(x)
    excess = x["payment_amount"] - x["required_minimum_payment"]
    total = sum(request.values(), ZERO)
    if total >= excess:
        # The request takes the whole excess. If it asks for more than that, the
        # text does not say which part of it gives way.
        return as_outputs(
            {
                n: (max(ZERO, excess - (total - request[n])), min(request[n], excess))
                for n in LETTERS
            }
        )
    owed = {n: x[f"balance_{n}_amount"] - request[n] for n in LETTERS}
    rest = in_order(x, excess - total, owed)
    return as_outputs(
        {n: (request[n] + rest[n][0], request[n] + rest[n][1]) for n in LETTERS}
    )


def valid(x):
    amounts = [x["payment_amount"], x["required_minimum_payment"]]
    for n in LETTERS:
        amounts += [
            x[f"balance_{n}_amount"],
            x[f"balance_{n}_apr"],
            x[f"requested_to_balance_{n}"],
        ]
    if any(amount < 0 for amount in amounts):
        return False
    # A program that is running has a position of 1 or more; otherwise it is 0.
    position = x["cycle_position_before_expiration"]
    if x["deferred_interest_balance"] == "none":
        if position != 0:
            return False
    elif position < 1:
        return False
    # A balance that is deferred or secured exists.
    for choice in (x["deferred_interest_balance"], x["secured_balance"]):
        n = letter_of(choice)
        if n is not None and x[f"balance_{n}_amount"] == 0:
            return False
    if not x["consumer_requested_allocation"]:
        return all(x[f"requested_to_balance_{n}"] == 0 for n in LETTERS)
    return True


def case(**changes):
    x = {
        "credit_card_account": True,
        "open_end_consumer_plan": True,
        "home_secured": False,
        "payment_amount": Decimal("300.00"),
        "required_minimum_payment": Decimal("100.00"),
        "balance_a_amount": Decimal("500.00"),
        "balance_a_apr": Decimal("10"),
        "balance_b_amount": Decimal("400.00"),
        "balance_b_apr": Decimal("20"),
        "balance_c_amount": Decimal("300.00"),
        "balance_c_apr": Decimal("15"),
        "deferred_interest_balance": "none",
        "cycle_position_before_expiration": 0,
        "secured_balance": "none",
        "consumer_requested_allocation": False,
        "issuer_opts_to_follow_request": False,
        "requested_to_balance_a": Decimal("0.00"),
        "requested_to_balance_b": Decimal("0.00"),
        "requested_to_balance_c": Decimal("0.00"),
    }
    x.update(changes)
    return x


def probes():
    D = Decimal
    out = [
        case(),
        case(credit_card_account=False),
        case(open_end_consumer_plan=False),
        case(home_secured=True),
    ]
    # No excess, then each balance just short of full, full, and just over:
    # the excess crosses 0, 400 (B), 700 (B and C) and 1200 (all).
    for full in ("100.00", "500.00", "800.00", "1300.00"):
        for step in ("-0.01", "0.00", "0.01"):
            out.append(case(payment_amount=D(full) + D(step)))
    out.append(case(payment_amount=D("1500.00")))
    # Each order of rates, rates just apart, and equal rates.
    for a, b, c in (
        ("10", "15", "20"),
        ("15", "10", "20"),
        ("20", "10", "15"),
        ("20", "15", "10"),
        ("15", "20", "10"),
        ("19.99", "20", "20.01"),
        ("20.01", "20", "19.99"),
        ("20", "20", "10"),
        ("10", "20", "20"),
        ("20", "20", "20"),
        ("0", "20", "0"),
    ):
        for payment in ("300.00", "700.00", "1100.00"):
            out.append(
                case(
                    balance_a_apr=D(a),
                    balance_b_apr=D(b),
                    balance_c_apr=D(c),
                    payment_amount=D(payment),
                )
            )
    out.append(case(balance_b_amount=D("0.00")))
    out.append(case(balance_b_amount=D("0.00"), balance_c_amount=D("0.00")))
    # Deferred interest: both sides of the last two billing cycles, with the
    # program on the balance with the highest, middle and lowest stated rate.
    for balance in CHOICES[1:]:
        for position in (1, 2, 3, 4):
            for payment in ("300.00", "700.00", "1100.00"):
                out.append(
                    case(
                        deferred_interest_balance=balance,
                        cycle_position_before_expiration=position,
                        payment_amount=D(payment),
                    )
                )
    # Another balance at a zero rate ties with the deferred one.
    for position in (2, 3):
        out.append(
            case(
                deferred_interest_balance="balance_b",
                cycle_position_before_expiration=position,
                balance_a_apr=D("0"),
                payment_amount=D("700.00"),
            )
        )
    # Requests: which balances they may cover, whether they are followed, and
    # whether they ask for less than, exactly or more than the excess of 200,
    # or for more than is owed.
    settings = (
        ("none", 0, "none"),
        ("none", 0, "balance_a"),
        ("none", 0, "balance_c"),
        ("balance_a", 3, "none"),
        ("balance_b", 3, "none"),
        ("balance_b", 2, "none"),
        ("balance_b", 1, "none"),
        ("balance_b", 3, "balance_a"),
    )
    requests = (
        ("50.00", "0.00", "0.00"),
        ("199.99", "0.00", "0.00"),
        ("200.00", "0.00", "0.00"),
        ("200.01", "0.00", "0.00"),
        ("100.00", "0.00", "100.00"),
        ("150.00", "0.00", "150.00"),
        ("0.00", "0.00", "200.00"),
    )
    for deferred, position, secured in settings:
        for a, b, c in requests:
            for follows in (True, False):
                out.append(
                    case(
                        deferred_interest_balance=deferred,
                        cycle_position_before_expiration=position,
                        secured_balance=secured,
                        consumer_requested_allocation=True,
                        issuer_opts_to_follow_request=follows,
                        requested_to_balance_a=D(a),
                        requested_to_balance_b=D(b),
                        requested_to_balance_c=D(c),
                    )
                )
        out.append(
            case(
                deferred_interest_balance=deferred,
                cycle_position_before_expiration=position,
                secured_balance=secured,
                payment_amount=D("700.00"),
                consumer_requested_allocation=True,
                issuer_opts_to_follow_request=True,
                requested_to_balance_a=D("600.00"),
            )
        )
    return out


VERSIONS: list[Rule] = [
    Rule(
        id="excess-payment-allocation",
        record="1026.53(a)#1",
        cite="12 CFR 1026.53(a) and (b)(1)(i), with (b)(1)(ii) and (b)(2)",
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
        outputs=(
            "excess_to_balance_a",
            "excess_to_balance_b",
            "excess_to_balance_c",
        ),
        readings={
            "request the issuer opts to follow sets the allocation": requested_order,
            "following a request is optional, so the general order always complies": general_order,
        },
        probes=probes,
        valid=valid,
        source="primary",
        notes=(
            "The two readings differ only where the issuer opts to follow a request "
            "that paragraph (b)(1)(ii) or (b)(2) lets it follow. Any split among "
            "balances with equal rates is allowed."
        ),
    )
]
