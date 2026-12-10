# KYCSY205

Rule ckycr-update. Line 23 CONTINUEs when days > 7, so WS-SLA-STATUS stays
blank, and OVERDUE is never set anywhere in the program. Proven: 9999 days, not
uploaded, prints an unmapped blank, but both readings require overdue=true. The
same happens at every span over 7 days (8 days, across Feb in a leap year, 30
days). 4 inputs written.
