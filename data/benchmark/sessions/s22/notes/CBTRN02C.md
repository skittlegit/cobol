# CBTRN02C

Line 208 sets WS-VALIDATION-FAIL-REASON to 1 before validation, and nothing
in 1500-VALIDATE-TRAN ever resets it to 0. The XREF lookup succeeds (line
390 runs), but line 372 sees a non-zero reason, so the account lookup (373)
and posting (212) never run and every transaction is written to the rejects
file. Posted is always false, which can't break the over-limit rule (it only
forbids posting). Lines 373-422 and 425-579 can't be reached from any rule
input, because the account and limit inputs only matter after the
unreachable branch. Functionally this is a defect (nothing ever posts), but
it doesn't break this rule. No findings.
