These programs depend on copybooks or subprograms that are not in their folders:

- OVDCHK1 (OVDLIST), OVDROUT2 (OVDREG2): all 10 document values are listed.
- SANCBAT2 (UNSCREG2), SCRNGATE1 (SANCREG): all 4 list values are listed.
- QTP19 (QTP19P, FK-PARTNER-LIMIT), TPPA01 (TPPALIM, PF-PARTNER-BO-PCT),
  QTP20 (subprogram QTP20K), TPPA02 (subprogram TPPA02S), REFADJ2 (WSCUTOFF):
  the threshold is unknown. Inputs place single-share values across 10.02-99.99
  (or refunds above the rule's cut-off at several limits) so that any limit
  above the rule's mark falls between two inputs.
- TPPA02 also never resets WS-FLAG between partners. If TPPA02S only ever sets
  'Y', a BO first partner gives a count of 4, not 1.
