# CBACT04C

`END-OF-FILE` is declared `VALUE 'Y'` (line 137), so `PERFORM UNTIL END-OF-FILE = 'Y'` (line 188) never iterates:
no category balance is read and no interest transaction is written. Every run reports interest 0, which is within
the rule's ceiling, so no input can produce a finding. Lines 189-220 and everything they reach are unreachable from
any rule input (confirmed by `run`: executes 181-188 then closes files).

Latent defect if the loop were fixed: payments sit in category 02 at 0% interest, so they would not reduce the
interest base (interest = (outstanding - refunds - reversals) x 1.25%), and a world rate of 0% would still be
charged 1.25%. Both would break the rule; they are not reachable as the program stands.
