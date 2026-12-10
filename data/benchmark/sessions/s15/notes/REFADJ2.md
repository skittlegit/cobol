# REFADJ2
- Line 24 inverts the test: refund < cutoff -> CONSENT, refund >= cutoff -> ADJUST. Any refund above the cut-off is adjusted without consent.
- Proven finding (one per prove call): limit 0, refund 0.01 -> consent_required=false; the rule requires true. Limit 1,000,000 / refund 5000.01 and limit 100,000 / refund 1000.01 have the same defect.
- The WSCUTOFF constants (1%, cap 5000) are themselves correct. A limit of 999,999,999.99 is too long for the field and was not run.
