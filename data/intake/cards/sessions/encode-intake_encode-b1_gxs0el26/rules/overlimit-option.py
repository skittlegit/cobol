from rulekit import Rule, Var, exactly

SETTINGS = ("enable", "disable")


def the_request_takes_effect(x):
    return {"overlimit_enabled": exactly(x["requested_setting"] == "enable")}


def probes():
    # Only two inputs exist; they are repeated to give the six probes asked for.
    return [{"requested_setting": setting} for setting in SETTINGS * 3]


VERSIONS: list[Rule] = [
    Rule(
        id="overlimit-option",
        record="12#10",
        cite=(
            "Paragraph 12(5), Explanation (i), RBI (Commercial Banks - Credit Cards "
            "and Debit Cards: Issuance and Conduct) Directions, 2025"
        ),
        effective="2025-11-28",
        inputs=(Var("requested_setting", "enum", SETTINGS),),
        outputs=("overlimit_enabled",),
        readings={
            "an option to enable or disable means the setting asked for takes effect": (
                the_request_takes_effect
            ),
        },
        probes=probes,
        source="primary",
    )
]
