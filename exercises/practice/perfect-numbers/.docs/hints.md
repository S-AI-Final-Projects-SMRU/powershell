
## PowerShell

### Returning values from functions

The reference implementation uses the `switch` statement with
explicit `return` statements to classify a number as perfect,
abundant, or deficient.

In PowerShell, the `return` keyword sends a value to the function's
output pipeline and exits the current function scope.

For example:

```powershell
function Get-Classification {
    return "perfect"
}

$result = Get-Classification
Write-Output $result
```

Output:

```text
perfect
```

### Watch out for unintended output

PowerShell functions send ordinary expressions to the output
pipeline too. This means that an expression written before
`return` can become an additional output value.

For example:

```powershell
function Get-Classification {
    "Checking number..."
    return "perfect"
}

$result = Get-Classification
$result
```

Output:

```text
Checking number...
perfect
```

The function produces two output values instead of one. This can
cause problems when a test expects only the classification.

A function that produces one output object normally gives a
scalar result when assigned to a variable. When it produces
multiple output objects, the result is collected into an array.

### Applying this to Perfect Numbers

The reference implementation uses a `switch` statement to compare
the sum of the proper divisors with the original number:

- `-eq` means equal to: return `"perfect"`.
- `-gt` means greater than: return `"abundant"`.
- `-lt` means less than: return `"deficient"`.

Each matching condition uses an explicit `return` statement.
This ensures that the function exits after producing its
classification.

Avoid adding debugging messages or other unintended expressions
to the function's output pipeline.

Reference:
[about_Return - Microsoft Learn](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_return)
