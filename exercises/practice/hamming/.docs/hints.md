
# Hints

## Debugging a Hamming distance calculation

Remember that the Hamming distance counts positions where the two strands contain different characters.

Compare corresponding characters at the same position. Do not count matching characters as differences.

A useful way to check your logic is to try two identical one-character strands:

- First strand: `A`
- Second strand: `A`
- Expected Hamming distance: `0`

If your function returns `1` for this input, check whether your comparison condition is counting matching characters instead of differing characters.

Also consider empty strands and strands of unequal lengths when testing your implementation.
