# Grains Isolated Test Runner

## Purpose

The R09-T009 runner validates the Grains exercise using its reference solution without modifying the learner's working solution.

It copies the complete exercise into a temporary directory, replaces the copied learner solution with the configured reference implementation, and runs the Pester tests against that temporary copy.

The original exercise remains unchanged.

## Requirements

The runner requires:

- Python 3.9 or newer.
- PowerShell 7 or newer.
- The Pester module installed and available to `pwsh`.

The implementation has been tested with Python 3.14.7, PowerShell 7.7.0-preview.4, and Pester 6.2.0.

## Run the focused validation

From the repository root, execute:

```bash
python3 tools/course_checks/r09-t009.py
```

The runner:

1. Reads `.meta/config.json` to resolve the solution, test, and example file paths.
2. Calculates the SHA-256 hash of the original learner solution.
3. Copies the complete Grains exercise, including hidden files, into a temporary directory.
4. Replaces only the copied solution with the configured reference implementation.
5. Runs the configured Pester test file using `Invoke-Pester -PassThru`.
6. Reports the actual number of executed tests and failed tests.
7. Checks the PowerShell process exit code.
8. Verifies that the original learner solution has not changed.
9. Verifies that the temporary directory has been cleaned up.

The runner fails if:

- Pester executes zero tests.
- One or more tests fail.
- The PowerShell process exits unsuccessfully.
- The Pester test counts cannot be read.
- The original learner solution changes.

## Run the automated checker

Execute:

```bash
python3 work/R09-T009/check.py
```

The automated checker runs three scenarios:

### Scenario 1: Successful reference validation

Uses the configured reference implementation and verifies that all 11 Grains tests pass.

Expected result:

- 11 tests executed.
- 0 failed tests.
- Exit code 0.

### Scenario 2: Deliberate test failure

Uses an intentionally incorrect reference implementation in a temporary exercise copy.

Expected result:

- Tests execute.
- One or more tests fail.
- The runner returns a non-zero exit code.

### Scenario 3: Zero-test validation

Uses an empty test file in a temporary exercise copy.

Expected result:

- 0 tests executed.
- The runner reports the zero-test condition.
- The runner returns a non-zero exit code.

Each scenario also checks that the learner solution remains unchanged and that the runner's temporary directory is cleaned up.

## Isolation and learner-file protection

The runner never replaces the learner's solution in the repository.

The reference implementation is copied only into the temporary exercise directory. The original solution is protected using SHA-256 hash comparisons before and after execution.

Python's `TemporaryDirectory` context manager handles temporary directory cleanup, including when validation raises an error.

The automated checker additionally verifies that the original learner solution and each scenario's learner solution remain unchanged.

## Configuration

The runner obtains the solution, test, and example paths from:

```text
exercises/practice/grains/.meta/config.json
```

This avoids relying on hardcoded solution and test filenames.

The runner validates configured paths before using them and rejects paths that escape the exercise directory.
