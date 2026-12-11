# CBTRN02C

The over-limit check at lines 403-413 rejects any transaction where projected > limit. Consent is always
false under the binding, so the check matches the rule. Prove found nothing at the 0.01 boundary, at a zero
limit, or at the top of the field range. The uncovered lines are file-status and abend paths that the
binding cannot reach. Conforms.
