
# Rectangles Reference Implementation: Complexity Study

## 1. Purpose

This document analyses the reference implementation in
`exercises/practice/rectangles/.meta/Rectangles.example.ps1`.

The implementation counts complete rectangles in an ASCII diagram.
A complete rectangle requires four valid corners and four valid sides.

The analysis uses the reference implementation without changing
the learner solution.

## 2. Input size definition

The input is a rectangular character grid.

Let:

- R = number of character rows.
- C = number of characters per row.
- H = number of valid horizontal edges extracted.

For the benchmark, a grid with r cell rows and c cell columns
contains 2r+1 character rows and 2c+1 characters per row.

All benchmark grids satisfy the exercise requirement that every
input row has the same length.

## 3. Algorithm analysis

The implementation has three main functions.

### Get-Rectangles

Handles empty input, calls ExtractEdge and passes the extracted
edges to CountRectangle.

### ExtractEdge

Visits each character in the input grid.

When a '+' character is encountered, it searches for possible
horizontal edges to the right and vertical edges below it.

Horizontal substring construction and regular-expression matching
can inspect up to O(C) characters per candidate. Across all
possible starting positions and rows, this gives an O(R*C^3)
upper bound.

Vertical edge construction repeatedly concatenates characters
and checks the resulting string with a regular expression.
The corresponding upper bound is O(C*R^3).

The horizontal edge collection uses PowerShell array +=.
Repeated array copying can therefore contribute O(H^2) work.

### CountRectangle

Examines pairs of extracted horizontal edges.

There are at most H*(H-1)/2 pairs. For each pair, the implementation
checks matching endpoints and looks up the required vertical edges.

Assuming expected constant-time vertical-edge lookups, this stage
has O(H^2) expected work.

### Overall upper bound

O(R*C^3 + C*R^3 + H^2)

This bound assumes regular-expression matching is linear in the
length of the inspected string and expected constant-time
vertical-edge lookups.

It describes an upper bound, not the exact runtime of every input.

## 4. Benchmark inputs

Three complete rectangular grids were used.

| Cell grid | Character dimensions | H | Expected rectangles |
|---|---:|---:|---:|
| 2 x 2 | 5 x 5 | 9 | 9 |
| 4 x 4 | 9 x 9 | 50 | 100 |
| 6 x 6 | 13 x 13 | 147 | 441 |

For a complete grid with r cell rows and c cell columns,
the expected rectangle count is:

(r*(r+1)/2) * (c*(c+1)/2)

Every benchmark result was checked against this expected value
before timing.

## 5. Measurement procedure

- Each input was executed five times for timing.
- A warm-up execution was performed before measurements.
- The median elapsed time was reported.
- All measurements used the same PowerShell process and environment.
- Correctness was checked before timing and during each timed run.

The Python checker uses a temporary copy of the exercise.
The reference implementation replaces the learner solution only
inside that temporary copy.

## 6. Measured results

| Cell grid | Expected | Actual | Median time |
|---|---:|---:|---:|
| 2 x 2 | 9 | 9 | 0.207600 ms |
| 4 x 4 | 100 | 100 | 0.782700 ms |
| 6 x 6 | 441 | 441 | 3.251000 ms |


All three benchmark results matched their expected values.

Each median is based on five repetitions. The individual timing
measurements are preserved in `work/R09-T005/results.json`.

## 7. Environment

- Python: 3.14.7
- PowerShell: 7.7.0-preview.4
- Pester: 6.2.0
- Operating environment: macOS

The exact recorded platform information is available in
`work/R09-T005/tool-versions.txt`.

## 8. Timing limitations

The measured interval covers calls to Get-Rectangles inside an
already-running PowerShell process.

It excludes:

- PowerShell process startup.
- Temporary directory creation and file copying.
- Pester test execution.
- Python startup and input generation.
- Evidence file writing.

PowerShell compilation time is not applicable to this script.

The measurements are specific to the tested environment and
input sizes. They do not establish a general runtime growth rate,
a speedup, or an exact asymptotic runtime.

## 9. Automated verification

Run:

`python3 work/R09-T005/check.py`

The checker verifies:

- All 14 enabled Pester tests pass.
- Zero-test and failed-test runs are rejected.
- Child process failures are rejected.
- All three benchmark results match their expected values.
- At least five timing repetitions are collected per input.
- The learner solution remains unchanged.

Evidence files:

- `work/R09-T005/inputs.json`
- `work/R09-T005/results.json`
- `work/R09-T005/tool-versions.txt`
