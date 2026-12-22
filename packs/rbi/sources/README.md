# Regulation sources

The primary RBI PDFs that every clause value, paragraph number and older
version in `../clauses.jsonl` traces back to. Each is pinned by sha256 in
`MANIFEST.json`; `tests/test_sources.py` checks the pins.

| File | Document | Role |
| --- | --- | --- |
| `cc-dc-directions-2025.pdf` | RBI (Commercial Banks – Credit Cards and Debit Cards: Issuance and Conduct) Directions, 2025 (RBI/DOR/2025-26/155, 2025-11-28) | Current card anchor |
| `cc-md-2022-as-issued.pdf` | Credit Card and Debit Card Master Direction 2022, as issued 2022-04-21 | Older versions |
| `cc-md-2022-consol-2024.pdf` | The same, updated as on 2024-03-07 | Older versions |
| `kyc-directions-2025.pdf` | RBI (Commercial Banks – KYC) Directions, 2025 (RBI/DOR/2025-26/169, 2025-11-28) | Current KYC anchor |
| `kyc-md-2016-final-consol.pdf` | KYC Master Direction 2016, consolidated through 2025 | Older versions |
| `kyc-md-2016-consol-pre-2023-10.pdf` | KYC Master Direction 2016, consolidated through 2018-07-12 | The 15% beneficial-owner side |
| `kyc-amend-2023-10-17.pdf` | KYC amendment of 2023-10-17, annexure | Beneficial-owner change event |
| `kyc-amend-2024-11-06.pdf` | KYC amendment of 2024-11-06 | CKYCR 7-day change event |

**Not yet pinned:** the amendment of 27 April 2026 (RBI/2026-27/29) that
replaces card paragraph 23(5), effective 2027-04-01. It is listed in
`MANIFEST.json` with status `secondary_only`. The RBI site refuses automated
downloads, so it has been read only in secondary copies. Rules that depend on
it produce no proven findings until its PDF is saved here and pinned.

## Text

`../text/*.jsonl` holds the text of each PDF split by paragraph, one record per
chunk with its paragraph number, version and effective date. It was extracted
from these PDFs on `master` (commit 0256a33d) and is kept as data; it is not
regenerated on this branch.
