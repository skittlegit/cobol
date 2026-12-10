# KYCSY205

- Line 18 has `CONTINUE` instead of `PERFORM 2000-CHECK-SLA`, so WS-SLA-STATUS stays blank and the output is unmapped. Lines 22-28 can never run from any input.
- Proven finding: received 2027-01-01, checked 2027-01-31, not uploaded -> overdue printed blank; both readings require true.
