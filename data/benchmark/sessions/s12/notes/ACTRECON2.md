# ACTRECON2

Rule card-activation. Line 19 `IF NOT (days > 30)` puts SEEKOTP inside the
30-day window and WAIT after it, so it is inverted. Proven: days 31, not
activated, consent not sought gives seek_consent=false, but both readings
require true. Days 30 is also a breach under the start-day-counted reading
only, so it is not a proven finding. 4 inputs run.
