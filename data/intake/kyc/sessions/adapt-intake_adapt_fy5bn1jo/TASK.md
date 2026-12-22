# Translate between two sets of names

Two teams described the same rules with different inputs and outputs.
`ours.json` and `theirs.json` hold, per rule, the names, kinds and meanings,
and the text the rule comes from. Write `adapters.py`, which turns a case in
our names into the same case in theirs:

    from datetime import timedelta
    from decimal import Decimal

    ADAPTERS = {
        "our-rule-id": [
            {
                "rule": "their-rule-id",
                "x": lambda x: {"their_input": x["our_input"], ...},
                "y": lambda x, y: {"their_output": y["our_output"], ...},
            },
        ],
    }

- One list per rule in `ours.json`, naming every one of their rules that
  decides the same thing. An empty list if none does.
- `x` takes our inputs and returns all of theirs. `y` takes our inputs and
  outputs and returns their outputs, or only those that ours determine.
- Say the same case, no more. Where they ask for something ours does not
  give, use the value that makes the case the ordinary one our rule is about,
  and say so in a comment. If they have dates where we have a count of days,
  start at 2026-01-05 and build dates that give that count. Return None from
  `x` if a case cannot be said in their names.
- Do not judge what the rules require. You are not told, and it does not
  matter here.

Values: ints are `int`; amounts and percentages `Decimal`; dates
`datetime.date`; bools `bool`; enums the strings listed. `adapters.py` may
import only calendar, datetime, decimal, itertools and math. Work only from
this folder. When it is written, read it back once for errors, then stop.


## Fix these first

A check of the files already in this folder found the problems below. Correct
the files, change nothing else, then stop.

- ckycr-update: notified_period_days is not int
- ckycr-upload: periodic_updation_date is not date
- ckycr-upload: updated_info_received_date is not date
- small-account-period: jail_address_proof_date is not date
- small-account-period: ovd_application_date is not date
- small-account-period: ovd_evidence_date is not date
