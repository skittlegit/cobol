# OVDCHK1

- The registry copybook (OVDLIST) lists all six OVDs correctly, but 1000-MAIN has `CONTINUE` (line 16) instead of `PERFORM 2000-SCREEN-OVD`, so WS-KYC-DECISION keeps its VALUE 'REJECT'.
- Proven: passport -> accepted false. All six OVDs are rejected (run on all six). Non-OVDs being rejected is correct, but only by accident.
- Lines 20-23 are dead code.
- Runs used: 7.
