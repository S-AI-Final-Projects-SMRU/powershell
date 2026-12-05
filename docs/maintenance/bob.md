
# Bob exercise test maintenance

## Purpose

This document explains how the Bob exercise metadata relates to its maintained Pester tests, how the tests are maintained, and how to verify them.

## Source files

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

The metadata contains 27 UUID entries. Of these, 26 are enabled and correspond to the 26 Pester `It` cases.

The following UUID-to-test mappings have been verified against `.meta/tests.toml` and `BobResponse.tests.ps1`:

| Metadata UUID | Metadata description | Pester test |
|---|---|---|
| `8a2e771d-d6f1-4e3f-b6c6-b41495556e37` | asking a question | `It "asking a question"` |
| `73a966dc-8017-47d6-bb32-cf07d1a5fcd9` | shouting | `It "shouting"` |
| `a5193c61-4a92-4f68-93e2-f554eb385ec6` | forceful question | `It "forceful question"` |

`Test Get-BobResponse` is the Pester `Describe` block containing all 26 individual tests. It is not a separate metadata case and therefore has no UUID mapping.

### Excluded multiple-line-question case

The metadata contains two entries with the description `multiple line question`:

- `66953780-165b-4e7e-8ce3-4bcb80b6385a` is excluded using `include = false`.
- `2c7278ac-f955-4eb4-bf8f-e33eb4116a15` is enabled and declares `reimplements = "66953780-165b-4e7e-8ce3-4bcb80b6385a"`.

The enabled replacement is represented by the single Pester test `It "multiple line question"`. The excluded original must not be counted as an additional active test.

## Verification

Run the metadata-to-test consistency check from the repository root:

```bash
python3 tools/course_checks/r09-t002.py
```

This verifies that:

- Every enabled metadata description matches a Pester test name.
- The required anchor tests are present.
- No duplicate Pester test names or enabled metadata descriptions exist.
- The expected excluded metadata entry is present.
- The expected `Describe` block exists.

Bob's Pester tests are manually maintained, so generated-output comparison and timestamp normalization are not applicable.

Run the reference implementation verification:

```bash
python3 work/R09-T002/check.py
```

This check should:

- Create separate temporary copies of the Bob exercise.
- Run the Pester tests against the unmodified learner stub and verify that at least one test fails.
- Substitute the reference implementation only in a separate temporary copy.
- Run the Pester tests against the reference implementation and verify that all tests pass.
- Check Pester result markers, test counts and PowerShell process exit codes.
- Verify that the original learner solution remains unchanged using a SHA-256 hash.
- Write the verification results to `work/R09-T002/results.json`.

The original learner solution must remain unsolved.

## Canonical source

The repository metadata is maintained in `exercises/practice/bob/.meta/tests.toml`. The corresponding canonical exercise specification is maintained by Exercism in the `problem-specifications` repository.

The exact pinned commit hash for the canonical specification has not yet been verified. Do not treat an unverified commit reference as authoritative.
