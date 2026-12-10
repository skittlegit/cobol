# TPPA02

The defect is in the called program TPPA02S.cbl: WS-PARTNER-LIMIT VALUE 15.00 (line 6) is used in `IF LK-PCT > WS-PARTNER-LIMIT` (line 13). That's the pre-2023-10-17 threshold; the rule in force is > 10%. Proven: capital 10.01 -> is_bo false. Any share in (10.00, 15.00] is missed.
