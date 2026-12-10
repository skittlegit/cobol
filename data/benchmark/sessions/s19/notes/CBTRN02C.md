Line 202 `PERFORM UNTIL END-OF-FILE NOT = 'Y'` with END-OF-FILE initialised to 'N' (line 146): the loop body
never runs, so nothing is validated or posted (CardDemo has `UNTIL END-OF-FILE = 'Y'`). Every run posts nothing,
which the over-limit rule always allows, so no finding is possible; the defect is that legitimate transactions are
never posted either. Lines 203-215 and all of 1000/1500/2000 paragraphs are unreachable from any input.
