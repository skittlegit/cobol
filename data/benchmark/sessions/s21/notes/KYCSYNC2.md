# KYCSYNC2

- Line 27: `IF WS-DAYS-SINCE-UPD < 7` -> OVERDUE. The direction is reversed. Fresh records are flagged and stale ones pass as INSLA.
- Proven: 8 days, not uploaded -> overdue false. Flagging fresh records overdue is allowed by the rule (it only requires a true flag), so the breach is the stale side.
- Ran 5, wrote 5.
