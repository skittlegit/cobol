from rulekit import Rule, Var, exactly


def closure_must_be_reported(x):
    if x["account_closed"]:
        return {"closure_reported": exactly(True)}
    return {}


def report_must_match_the_account(x):
    return {"closure_reported": exactly(x["account_closed"])}


def probes():
    # The single yes/no input has only two cases; they are repeated to give six.
    return [{"account_closed": closed} for closed in (True, False) * 3]


VERSIONS: list[Rule] = [
    Rule(
        id="closure-cic-report",
        record="19#8",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 19, Explanation"
        ),
        effective="2025-11-28",
        inputs=(Var("account_closed", "bool"),),
        outputs=("closure_reported",),
        readings={
            "a closure must be reported; nothing is said of open accounts": (
                closure_must_be_reported
            ),
            "'suitably' also bars reporting an open account as closed": (
                report_must_match_the_account
            ),
        },
        probes=probes,
        source="primary",
    )
]
