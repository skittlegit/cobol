WS-PROJECTED-BAL and WS-CREDIT-LIMIT are PIC 9(7), so whole rupees only. An over-limit
of less than one rupee (for example 5000.50 against 5000.00) is truncated to an equal
value, so the transaction posts without consent. Those inputs have a fraction that does
not fit the integer PICTURE. The sweep itself fed fractions (0.01) into these fields; if
the harness rejects them, the integer inputs in the file still cover the boundary.
