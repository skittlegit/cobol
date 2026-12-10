# KYCSY206

1000-MAIN has CONTINUE where KYCSY203/204 have PERFORM 2000-CHECK-SLA, so
WS-SLA-STATUS stays blank. The output is "unmapped:" (blank), which is not
True. Proven finding: received 2027-01-01, checked 2027-01-09, not uploaded
(8 days); both counting readings require overdue = True.

The sweep lists no statements as never run, yet lines 22-28 cannot be reached
because nothing performs 2000-CHECK-SLA.
