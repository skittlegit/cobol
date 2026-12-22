"""The documents' names and dates, shared by the RBI rules."""

from __future__ import annotations

from rulekit import dec

ANCHOR = "2025-11-28"


CC_2022 = "RBI Master Direction - Credit Card and Debit Card - Issuance and Conduct Directions, 2022"


CC_2024 = f"{CC_2022} (updated as on 2024-03-07)"


CC_2025 = "RBI (Commercial Banks - Credit Cards and Debit Cards) Directions, 2025"


KYC_2016 = "RBI Master Direction - Know Your Customer (KYC) Direction, 2016"


KYC_2025 = "RBI (Commercial Banks - KYC) Directions, 2025"


CC_2022_FROM = "2022-07-01"  # para 1(b): "effective from July 01, 2022"


CC_2024_FROM = "2024-03-07"  # the amendment's date; the pinned text gives no other


LAKH = dec(100000)
