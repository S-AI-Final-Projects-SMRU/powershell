
# Largest Series Product: Maintenance and Validation

## 1. Exercise overview

The `largest-series-product` exercise calculates the largest product of
a contiguous series of digits for a given span.

The exercise configuration is stored in:

`exercises/practice/largest-series-product/.meta/config.json`

The `files` object in this configuration defines the solution, test,
and example files.

## 2. Configured file roles

| Role | Configured path | Purpose |
|---|---|---|
| Solution | `LargestSeriesProduct.ps1` | Learner's implementation |
| Test | `LargestSeriesProduct.tests.ps1` | Pester test cases |
| Example | `.meta/LargestSeriesProduct.example.ps1` | Reference implementation |

The checker reads these paths from `config.json`. It does not assume
that filenames can be discovered using naming conventions.

Every configured path is checked to ensure that:

- It is a non-empty relative path.
- It does not contain parent-directory traversal.
- Its resolved location remains inside the exercise directory.
- The declared file exists.

## 3. Validation process

Run the configuration checker from the repository root:

```bash
python3 tools/course_checks/r09-t008.py
```

Run the reference implementation validation:

```bash
python3 work/R09-T008/check.py
```

The reference validation performs the following steps:

1. Validates the exercise configuration.
2. Reads the solution, test, and example paths from `config.json`.
3. Creates a temporary copy of the exercise.
4. Replaces the learner solution in that temporary copy with the
   configured reference implementation.
5. Runs Pester from the copied exercise directory.
6. Checks the Pester process exit code and test counts.
7. Reports a failure if zero tests run or any test fails.

The original learner solution, generated tests, and reference
implementation are not modified by this process.

## 4. Validation results

The reference validation completed successfully:

| Check | Expected | Actual |
|---|---:|---:|
| Pester tests executed | 13 | 13 |
| Pester failures | 0 | 0 |
| Configuration errors | 0 | 0 |

Result: **13 tests passed, 0 failed.**

## 5. Metadata coverage findings

The metadata file is:

`exercises/practice/largest-series-product/.meta/tests.toml`

Two enabled metadata descriptions are absent from the generated
Pester test file:

- `reports 1 for empty string and empty product (0 span)`
- `reports 1 for nonempty string and empty product (0 span)`

The reference implementation was also checked directly for both
zero-span inputs.

| Input | Metadata description implies | Observed reference result |
|---|---:|---:|
| Empty digits, span 0 | 1 | 1 |
| Digits `123`, span 0 | 1 | 6 |

The nonempty zero-span behavior therefore differs from the metadata
expectation.

The exercise instructions do not currently define zero-span behavior.
This discrepancy requires specification review before changing the
generated tests, metadata, or reference implementation.

These findings are reported separately from configuration errors.
They do not change the result of the existing 13-test reference
validation.

## 6. Files intentionally left unchanged

The following exercise files are treated as inputs to this validation:

- `LargestSeriesProduct.ps1`
- `LargestSeriesProduct.tests.ps1`
- `.meta/LargestSeriesProduct.example.ps1`
- `.meta/tests.toml`
- `.meta/config.json`

No changes to these files are required for the current validation work.
