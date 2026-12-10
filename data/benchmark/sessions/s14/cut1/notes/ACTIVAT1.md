# ACTIVAT1

Program: activated -> NONE; days >= 30 and consent-days > 7 -> CLOSE; days >= 30 -> SEEKOTP; else WAIT.
Seeking at day 30 (start counted) and closing at working day 8 satisfy the not-counted reading. Since consent days
are 0 whenever consent was not sought (validity), every unsought card past 30 days gets SEEKOTP. No findings in 4 runs.
