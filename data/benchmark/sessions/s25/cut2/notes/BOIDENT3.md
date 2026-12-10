# BOIDENT3

Claim: conforms. Binding fixes entity type 'P' and control 'N', so only the
partnership branch (`> 10.00` on max(capital, profit)) runs. Lines 25-26
(company branch, which never sets BO) and 33 (15% for other entities) cannot
be reached through the binding; they would be wrong for other entity types
but that is outside this rule. Three-decimal percentages are refused by the
field. 4 runs, no findings.
