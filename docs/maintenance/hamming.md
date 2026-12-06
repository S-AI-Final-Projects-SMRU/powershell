
# Hamming Exercise Maintenance Notes

## Mutation testing

### Purpose

Verify that the existing Hamming test suite detects an incorrect comparison condition in the reference implementation.

### Reference implementation

The reference implementation compares corresponding characters and increments the Hamming distance when the characters differ.

Original condition:

```powershell
if ( $first[$i] -ne $second[$i] ) {
```

### Deliberate mutant

For mutation testing, the comparison operator was changed from `-ne` (not equal) to `-eq` (equal):

```powershell
if ( $first[$i] -eq $second[$i] ) {
```

This mutant incorrectly counts matching characters instead of differing characters.

The mutation was applied only to a temporary copy of the exercise. The committed reference example and learner solution were not changed by the checker.

### Existing test that rejects the mutant

- Test name: `single letter identical strands`
- Metadata test ID: `54681314-eee2-439a-9db0-b0636c656156`

Diagnostic input:

| Input | Value |
|---|---|
| First strand | `A` |
| Second strand | `A` |
| Expected Hamming distance | `0` |
| Mutant result | `1` |

The existing test correctly rejects the mutant.

### Verification results

PowerShell/Pester test execution:

| Implementation | Passed | Failed | Total |
|---|---:|---:|---:|
| Learner stub | 0 | 9 | 9 |
| Original reference | 9 | 0 | 9 |
| Mutant reference | 5 | 4 | 9 |

The learner stub remains intentionally unimplemented.

The original reference implementation passes all nine tests. The mutant fails four tests, including the identified single-letter identical-strands test.

### Conclusion

The existing test suite detects this deliberate mutation. No additional test case is required for this mutation.

The diagnostic input demonstrates why the comparison must count differing characters rather than matching characters.
