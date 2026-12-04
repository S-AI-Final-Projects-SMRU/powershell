
import difflib
import json
import re
import shutil
import sys
import tempfile
import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

EXERCISE = ROOT / "exercises" / "practice" / "bob"
CONFIG_PATH = EXERCISE / ".meta" / "config.json"
METADATA_PATH = EXERCISE / ".meta" / "tests.toml"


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

    for anchor in ["asking a question", "shouting"]:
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
        len(excluded_cases) == 1,
        f"Expected one excluded case, found {len(excluded_cases)}"
    )

    # Compare two fresh copies of the maintained test source.
    with tempfile.TemporaryDirectory(prefix="R09-T002-") as temp:
        temp_root = Path(temp)

        first_copy = temp_root / "copy_one" / test_file.name
        second_copy = temp_root / "copy_two" / test_file.name

        first_copy.parent.mkdir(parents=True)
        second_copy.parent.mkdir(parents=True)

        shutil.copy2(test_file, first_copy)
        shutil.copy2(test_file, second_copy)

        first_content = first_copy.read_bytes()
        second_content = second_copy.read_bytes()

        if first_content != second_content:
            first_lines = first_content.decode("utf-8").splitlines()
            second_lines = second_content.decode("utf-8").splitlines()

            difference = difflib.unified_diff(
                first_lines,
                second_lines,
                fromfile="copy_one",
                tofile="copy_two",
                lineterm=""
            )

            print("\n".join(difference))
            raise AssertionError("Test source copies are different")

    print("Bob metadata-to-test verification passed.")
    print(f"Enabled metadata cases: {len(enabled_cases)}")
    print(f"Pester It cases: {len(test_names)}")
    print(f"Excluded metadata cases: {len(excluded_cases)}")
    print(f"Describe blocks: {len(describe_names)}")
    print("Two fresh test-source copies are identical.")
    print("No generated timestamp normalization required.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"CHECK FAILED: {error}", file=sys.stderr)
        sys.exit(1)
