# LATEFEE2

- Gate (`days > 3`) and base (outstanding only, total due unread) satisfy the rule. No findings.
- Line 22 is a real defect outside what the rule checks: `.025 / WS-OUTSTANDING` instead of `.025 * WS-OUTSTANDING`. Outstanding 0.01 -> charge 2.50; larger balances get near-zero charges. Outstanding 0 divides by zero; GnuCOBOL leaves WS-CHARGE at 0 (no abend), so the "no charge when nothing outstanding" limb still holds.
- The rule puts no ceiling on the charge once more than 3 days past due, so the wrong formula is not a provable breach.
