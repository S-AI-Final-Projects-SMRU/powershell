
# Hints

## Understanding the test cases

The exercise asks you to calculate the square root of a given number.

The input is a positive whole number, called `Radicand`. The exercise only requires handling inputs whose square roots are also positive whole numbers.

The Pester test file contains a `Describe` block named `Square root test cases`. This block groups the individual tests together.

Each `It` block describes one test:

| Test description | Input (`Radicand`) | Expected result |
|---|---:|---:|
| root of 1 | 1 | 1 |
| root of 4 | 4 | 2 |
| root of 25 | 25 | 5 |
| root of 81 | 81 | 9 |
| root of 196 | 196 | 14 |
| root of 65025 | 65025 | 255 |

### Understanding the first two tests

- **root of 1:** The expected result is 1 because 1 multiplied by 1 equals 1.
- **root of 4:** The expected result is 2 because 2 multiplied by 2 equals 4.

The remaining tests follow the same mathematical relationship: the expected result multiplied by itself must equal the input.

## Understanding the PowerShell tests

The function is called with the named parameter `-Radicand`.

For example:

    Get-SquareRoot -Radicand 4

The Pester assertion uses `Should -Be` to compare the function's returned value with the expected value.

Each test is independent. The test descriptions identify the input being checked; they do not establish an execution order requirement.

## Input contract and unspecified cases

The instructions specify positive whole-number inputs and require support only when the square-root result is a positive whole number.

For example, 2 and 3 are valid positive whole-number inputs, but their square roots are not whole numbers. Handling those results is not required by this exercise.

Zero, negative numbers, and fractional inputs are outside the stated input contract.

The exercise does not specify additional error-handling, rounding, or ordering requirements for cases outside its required behavior. Do not assume extra requirements that are not stated in the instructions or tests.
