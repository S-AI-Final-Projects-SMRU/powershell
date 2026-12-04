# Bob exercise test maintenance

## Purpose

This page documents how the Bob exercise test metadata relates to its maintained Pester test source.

## Source files

The following files are involved:

| File | Purpose |
|---|---|
| `.meta/tests.toml` | Stores test UUIDs, descriptions, exclusions and reimplementation relationships |
| `BobResponse.tests.ps1` | Maintained Pester test definitions |
| `.meta/BobResponse.example.ps1` | Reference implementation used to verify the tests |
| `.meta/config.json` | Defines the solution, test and example file paths |
| `.docs/instructions.md` | Describes Bob's expected responses |

## Generation and maintenance

The Bob Pester test file is maintained by hand. No per-exercise Jinja template or Bob-specific test generator was found.

The track-level test runner is `bin/run-tests.ps1`. It copies test files into a temporary directory, substitutes the example implementation and runs Pester.

The metadata is synchronized separately using Configlet:

```bash
./bin/fetch-configlet
./bin/configlet sync
```

These commands fetch Configlet and synchronize `tests.toml`; they do not generate `BobResponse.tests.ps1`.

## Case-to-output mapping

The `Test Get-BobResponse` Describe block contains 26 individual Pester cases.

| Test case | Expected response |
|---|---|
| asking a question | Sure. |
| shouting | Whoa, chill out! |
| forceful question | Calm down, I know what I'm doing! |
| silence | Fine. Be that way! |
| stating something | Whatever. |
| asking a numeric question | Sure. |
| asking gibberish | Sure. |
| question with no letters | Sure. |
| non-letters with question | Sure. |
| prattling on | Sure. |
| ending with whitespace | Sure. |
| multiple line question | Sure. |
| shouting gibberish | Whoa, chill out! |
| shouting a statement containing a question mark | Whoa, chill out! |
| shouting numbers | Whoa, chill out! |
| shouting with special characters | Whoa, chill out! |
| shouting with no exclamation mark | Whoa, chill out! |
| prolonged silence | Fine. Be that way! |
| alternate silence | Fine. Be that way! |
| other whitespace | Fine. Be that way! |
| talking forcefully | Whatever. |
| using acronyms in regular speech | Whatever. |
| no letters | Whatever. |
| statement containing question mark | Whatever. |
| starting with whitespace | Whatever. |
| non-question ending with whitespace | Whatever. |

## Important metadata relationship

The three anchor checks are:

- `Test Get-BobResponse`: the Pester Describe block.
- `asking a question`: a Pester It case mapped to its metadata description.
- `shouting`: a Pester It case mapped to its metadata description.

The metadata contains 27 UUID entries. One entry is excluded and its replacement is identified through `reimplements`. Therefore, 26 enabled metadata cases correspond to the 26 Pester It cases.

The excluded multiple-line-question case must not be counted as an additional active test.

## Verification

Run the metadata-to-test consistency check from the repository root:

```bash
python3 tools/course_checks/r09-t002.py
```

This verifies that:

- Every enabled metadata case has a corresponding Pester test.
- The required anchor cases are present.
- No duplicate Pester test names exist.
- Two fresh copies of the maintained test source are identical.

Run the reference implementation verification:

```bash
python3 work/R09-T002/check.py
```

This check:

- Creates a temporary copy of the Bob exercise, including hidden files.
- Substitutes the reference implementation only in the temporary copy.
- Runs the Pester tests using PowerShell.
- Checks that at least one test executes and that no tests fail.
- Checks the PowerShell process exit code.
- Verifies that the original learner solution remains unchanged using a SHA-256 hash.

The Bob Pester test file is maintained manually. No Bob-specific test-generation template or generator was found. Configlet synchronizes metadata; it does not generate the Pester test file.