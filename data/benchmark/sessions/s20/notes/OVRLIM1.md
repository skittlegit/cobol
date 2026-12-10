# OVRLIM1

- 1500-LOAD-CONSENT (lines 36-39) is never PERFORMed; line 27 is a bare CONTINUE where the call
  should be. Consent on file stays 'N', so over-limit transactions are always refused even with
  consent. Stricter than the rule; not a finding.
- Fields are PIC 9(7) integers; fractional amounts are refused by the harness, so the
  "cent over the limit" truncation case is not reachable.
