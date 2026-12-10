# ACTRECON2

The condition at line 19 is inverted. When an unactivated card is more than 30 days from issue, the program goes to WAIT (line 26), which means seek_consent is false. The rule requires seek_consent to be true. `prove` showed a finding at days=31, unactivated, consent not sought, and it breaks both readings. At days=30 the program shows SEEKOTP, which the counted reading allows, so that run is not a finding.
