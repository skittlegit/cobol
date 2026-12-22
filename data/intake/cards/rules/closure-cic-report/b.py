from rulekit import Rule, Var, exactly


def closed_accounts_must_be_reported(x):
    """The duty arises on closure; nothing is said of accounts still open."""
    if x["account_closed"]:
        return {"closure_reported": exactly(True)}
    return {}


def suitably_also_means_accurately(x):
    """Reporting "suitably" also rules out reporting an open account as closed."""
    return {"closure_reported": exactly(bool(x["account_closed"]))}


def probes():
    # The one input has only two values; they are repeated to give six probes.
    return [{"account_closed": closed} for closed in (True, False) * 3]


VERSIONS = [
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
            "closed_accounts_must_be_reported": closed_accounts_must_be_reported,
            "suitably_also_means_accurately": suitably_also_means_accurately,
        },
        probes=probes,
        source="primary",
    )
]
