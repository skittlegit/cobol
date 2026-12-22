from rulekit import Rule, Var, exactly

from itertools import product

UNSC_LISTS = ("on_isil_al_qaida_list", "on_taliban_list")
ORDER_LISTS = ("on_2007_order_schedules",)


def _reading(barring_lists):
    def reading(x):
        if any(x[name] for name in barring_lists):
            return {"account_allowed": exactly(False)}
        return {}

    return reading


def probes():
    names = UNSC_LISTS + ORDER_LISTS
    return [dict(zip(names, values)) for values in product((True, False), repeat=3)]


VERSIONS: list[Rule] = [
    Rule(
        id="sanctions-list-account",
        record="56#1",
        cite="RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
        "paragraph 56(1), with (2)",
        effective="2025-11-28",
        inputs=(
            Var("on_isil_al_qaida_list", "bool"),
            Var("on_taliban_list", "bool"),
            Var("on_2007_order_schedules", "bool"),
        ),
        outputs=("account_allowed",),
        readings={
            "only the two UNSC lists bar an account; the 2007 Order lists are to be "
            "referred to": _reading(UNSC_LISTS),
            "the 2007 Order lists bar an account as the UNSC lists do": _reading(
                UNSC_LISTS + ORDER_LISTS
            ),
        },
        probes=probes,
        source="primary",
    )
]
