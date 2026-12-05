import json
import re
import sys
import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

EXERCISE = ROOT / "exercises" / "practice" / "bob"
CONFIG_PATH = EXERCISE / ".meta" / "config.json"
METADATA_PATH = EXERCISE / ".meta" / "tests.toml"

EXCLUDED_UUID = "66953780-165b-4e7e-8ce3-4bcb80b6385a"
REPLACEMENT_UUID = "2c7278ac-f955-4eb4-bf8f-e33eb4116a15"


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def main():
    with CONFIG_PATH.open("r", encoding="utf-8") as file:
        config = json.load(file)

    test_file = EXERCISE / config["files"]["test"][0]
    example_file = EXERCISE / config["files"]["example"][0]

    check(test_file.is_file(), f"Test file not found: {test_file}")
    check(example_file.is_file(), f"Example file not found: {example_file}")

    with METADATA_PATH.open("rb") as file:
        metadata = tomllib.load(file)

    test_source = test_file.read_text(encoding="utf-8")

    describe_names = re.findall(
        r'^\s*Describe\s+"([^"]+)"',
        test_source,
        re.MULTILINE
    )

    test_names = re.findall(
        r'^\s*It\s+"([^"]+)"',
        test_source,
        re.MULTILINE
    )

    enabled_cases = [
        case["description"]
        for case in metadata.values()
        if case.get("include", True)
    ]

    excluded_cases = [
        case
        for case in metadata.values()
        if case.get("include", True) is False
    ]

    check(
        "Test Get-BobResponse" in describe_names,
        "Missing Describe block: Test Get-BobResponse"
    )

    for anchor in [
        "asking a question",
        "shouting",
        "forceful question"
    ]:
        check(anchor in test_names, f"Missing anchor test: {anchor}")

    check(
        len(test_names) == len(set(test_names)),
        "Duplicate Pester test names found"
    )

    check(
        len(enabled_cases) == len(set(enabled_cases)),
        "Duplicate enabled metadata descriptions found"
    )

    check(
        set(enabled_cases) == set(test_names),
        "Metadata descriptions do not match Pester test names"
    )

    check(
        EXCLUDED_UUID in metadata,
        f"Excluded UUID not found: {EXCLUDED_UUID}"
    )

    check(
        REPLACEMENT_UUID in metadata,
        f"Replacement UUID not found: {REPLACEMENT_UUID}"
    )

    excluded = metadata[EXCLUDED_UUID]
    replacement = metadata[REPLACEMENT_UUID]

    check(
        excluded.get("include", True) is False,
        "Original multiple line question case must be excluded"
    )

    check(
        replacement.get("include", True) is True,
        "Replacement multiple line question case must be enabled"
    )

    check(
        replacement.get("reimplements") == EXCLUDED_UUID,
        "Replacement does not reference the excluded UUID"
    )

    check(
        excluded.get("description") == "multiple line question"
        and replacement.get("description") == "multiple line question",
        "Excluded and replacement descriptions do not match"
    )

    check(
        len(excluded_cases) == 1,
        f"Expected one excluded case, found {len(excluded_cases)}"
    )

    print("Bob metadata-to-test verification passed.")
    print(f"Enabled metadata cases: {len(enabled_cases)}")
    print(f"Pester It cases: {len(test_names)}")
    print(f"Excluded metadata cases: {len(excluded_cases)}")
    print(f"Describe blocks: {len(describe_names)}")
    print("Excluded/replacement UUID relationship verified.")
    print(
        "Generated-output comparison: not applicable; "
        "Bob Pester tests are manually maintained."
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"CHECK FAILED: {error}", file=sys.stderr)
        sys.exit(1)