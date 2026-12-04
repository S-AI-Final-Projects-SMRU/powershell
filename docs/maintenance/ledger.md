
# Ledger Test Case Rationale

This document records why each canonical Ledger test case is included or excluded from the exercise test suite.

| UUID | Test case | Decision | Rationale |
|---|---|---|---|
| `d131ecae-a30e-436c-b8f3-858039a27234` | Empty ledger | Include | Verifies the correct table header is displayed when there are no transactions. |
| `ce4618d2-9379-4eca-b207-9df1c4ec8aaa` | One entry | Include | Verifies formatting of a single transaction, including date, description, currency and amount. |
| `8d02e9cb-e6ee-4b77-9ce4-e5aec8eb5ccb` | Credit and debit | Include | Verifies positive and negative transactions and their ordering. |
| `502c4106-0371-4e7c-a7d8-9ce33f16ccb1` | Multiple entries on same date ordered by description | Exclude | Superseded by UUID `9c70709f-cbbd-4b3b-b367-81d7c6101de4`, which explicitly reimplements this case. |
| `29dd3659-6c2d-4380-94a8-6d96086e28e1` | Final order tie breaker is change | Include | Verifies ordering by transaction amount when date and description are equal. |
| `9b9712a6-f779-4f5c-a759-af65615fcbb9` | Overlong description is truncated | Include | Verifies that long descriptions are truncated to fit the ledger format. |
| `67318aad-af53-4f3d-aa19-1293b4d4c924` | Euros | Include | Verifies euro currency symbol and monetary formatting. |
| `bdc499b6-51f5-4117-95f2-43cb6737208e` | Dutch locale | Include | Verifies Dutch date, headings, decimal separators and currency placement. |
| `86591cd4-1379-4208-ae54-0ee2652b4670` | Dutch locale and euros | Include | Verifies euro formatting with the Dutch locale. |
| `876bcec8-d7d7-4ba4-82bd-b836ac87c5d2` | Dutch negative number with 3 digits before decimal point | Include | Verifies negative monetary formatting under the Dutch locale. |
| `29670d1c-56be-492a-9c5e-427e4b766309` | American negative number with 3 digits before decimal point | Include | Verifies negative monetary formatting under the American locale. |
| `9c70709f-cbbd-4b3b-b367-81d7c6101de4` | Multiple entries on same date ordered by description | Include | Replacement case for the excluded UUID; verifies ordering by description for entries sharing a date. |

## Summary

- Canonical UUID entries reviewed: 12
- Included entries: 11
- Excluded entries: 1
- Exclusion reason: Explicit reimplementation relationship.

## Inclusion Count Comparison

| Metric | Before | After |
|---|---:|---:|
| Included cases | 11 | 11 |
| Excluded cases | 1 | 1 |
| Total cases | 12 | 12 |

No inclusion or exclusion values were changed during this update.
The changes only document the existing decisions and the
reimplementation relationship between the selected UUIDs.
