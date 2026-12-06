
# Ledger Test Case Rationale

This document records why each canonical Ledger test case is included or excluded from the exercise test suite. The decisions are based on the test coverage in `Ledger.tests.ps1` and the reference implementation in `.meta/Ledger.example.ps1`.

| UUID | Test case | Decision | Rationale |
|---|---|---|---|
| `d131ecae-a30e-436c-b8f3-858039a27234` | Empty ledger | Include | Verifies that an empty ledger displays the expected table header without transaction rows. |
| `ce4618d2-9379-4eca-b207-9df1c4ec8aaa` | One entry | Include | Verifies formatting of one transaction, including its date, description, currency and amount. |
| `8d02e9cb-e6ee-4b77-9ce4-e5aec8eb5ccb` | Credit and debit | Include | Verifies that positive and negative transaction amounts are formatted and ordered correctly. |
| `502c4106-0371-4e7c-a7d8-9ce33f16ccb1` | Multiple entries on same date ordered by description | Exclude | The Pester test `multiple entries on same date ordered by description` is duplicated in `Ledger.tests.ps1`. The reference implementation sorts entries using `Sort-Object Date, Desc, Change`, so description ordering is covered by the retained replacement UUID `9c70709f-cbbd-4b3b-b367-81d7c6101de4`. Keeping both cases would duplicate coverage. |
| `29dd3659-6c2d-4380-94a8-6d96086e28e1` | Final order tie breaker is change | Include | Verifies that transaction amount (`Change`) determines the final ordering when date and description are equal. |
| `9b9712a6-f779-4f5c-a759-af65615fcbb9` | Overlong description is truncated | Include | Verifies that descriptions exceeding the available display width are truncated to preserve the ledger format. |
| `67318aad-af53-4f3d-aa19-1293b4d4c924` | Euros | Include | Verifies the euro currency symbol and the corresponding monetary formatting. |
| `bdc499b6-51f5-4117-95f2-43cb6737208e` | Dutch locale | Include | Verifies Dutch date formatting, translated headings, decimal separators and currency placement. |
| `86591cd4-1379-4208-ae54-0ee2652b4670` | Dutch locale and euros | Include | Verifies euro currency formatting when the Dutch locale is active. |
| `876bcec8-d7d7-4ba4-82bd-b836ac87c5d2` | Dutch negative number with 3 digits before decimal point | Include | Verifies the formatting of a negative amount with three digits before the decimal separator under the Dutch locale. |
| `29670d1c-56be-492a-9c5e-427e4b766309` | American negative number with 3 digits before decimal point | Include | Verifies the formatting of a negative amount with three digits before the decimal point under the American locale. |
| `9c70709f-cbbd-4b3b-b367-81d7c6101de4` | Multiple entries on same date ordered by description | Include | Retained replacement for UUID `502c4106-0371-4e7c-a7d8-9ce33f16ccb1`. It preserves coverage of description-based ordering for entries sharing a date, corresponding to the `Sort-Object Date, Desc, Change` operation in the reference implementation. |

## Summary

- Canonical UUID entries reviewed: 12
- Included entries: 11
- Excluded entries: 1
- Exclusion reason: Duplicate test coverage with an explicit reimplementation relationship.

## Inclusion Count Comparison

| Metric | Before | After |
|---|---:|---:|
| Included cases | 11 | 11 |
| Excluded cases | 1 | 1 |
| Total cases | 12 | 12 |

The update preserves the existing inclusion and exclusion counts from the main branch. It strengthens the rationale for the excluded case and documents the replacement relationship.
