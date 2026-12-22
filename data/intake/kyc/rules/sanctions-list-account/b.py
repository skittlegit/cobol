from rulekit import Rule, Var, exactly

from itertools import product

INPUTS = (
    "on_isil_al_qaida_list",
    "on_taliban_list",
    "on_2007_order_schedules",
)


def make_reading(lists):
    def read(x):
        if any(x[name] for name in lists):
            return {"account_allowed": exactly(False)}
        return {}  # the text does not require an account for anyone else

    return read


def probes():
    return [
        dict(zip(INPUTS, values)) for values in product((True, False), repeat=3)
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="sanctions-list-account",
        record="56#1",
        cite=(
            "RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
            "paragraph 56(1)"
        ),
        effective="2025-11-28",
        inputs=tuple(Var(name, "bool") for name in INPUTS),
        outputs=("account_allowed",),
        readings={
            "only_the_two_unsc_lists_bar_an_account": make_reading(INPUTS[:2]),
            "the_2007_order_schedules_bar_an_account_too": make_reading(INPUTS),
        },
        probes=probes,
        source="primary",
        notes=(
            "Paragraph 56(1) bars accounts for names on the two UNSC lists. "
            "Paragraph 56(2) has the bank refer to the 2007 Order's Schedules "
            "'also' and take them into account, without repeating the bar."
        ),
    )
]
