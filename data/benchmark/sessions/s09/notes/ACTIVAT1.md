# ACTIVAT1
- Line 26 tests `< 30` where the rule triggers after 30 days: unactivated, unsought card at 31 days prints WAIT (seek_consent false). Proven.
- Close (line 28) needs days < 30 and consent days > 7, but a valid input with consent sought has days >= 30 + wd, so line 28 is unreachable with valid inputs; refused-consent cards past 7 WD (e.g. 38 days / 8 WD) print WAIT, close=false while the rule requires close=true.
- Runs: 4 distinct inputs. The `run` call repeated one of the `prove` inputs.
