# ACTIVAT1
- Line 23 tests `WS-ACTIVATED NOT = 'Y'` and sets NONE: the activation check is inverted, so unactivated cards never get SEEKOTP/CLOSE.
- Proven: days 31, not activated, consent not sought -> seek_consent false (both readings need true).
- Also observed: days 38, sought, refused, 8 working days -> close false (rule needs close). prove reports one finding per call.
- Lines 26-33 run only for activated cards, where the rule requires nothing.
