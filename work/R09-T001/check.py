import json
import shutil
import subprocess
import tempfile
import platform
import sys
import tomllib
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]

EXERCISE_DIR = REPO_ROOT / "exercises" / "practice" / "ledger"
CONFIG_PATH = EXERCISE_DIR / ".meta" / "config.json"
TESTS_TOML = EXERCISE_DIR / ".meta" / "tests.toml"
EVIDENCE_DIR = REPO_ROOT / "work" / "R09-T001" / "evidence"

EXCLUDED_UUID = "502c4106-0371-4e7c-a7d8-9ce33f16ccb1"
REPLACEMENT_UUID = "9c70709f-cbbd-4b3b-b367-81d7c6101de4"

EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)


def get_metadata_counts(metadata):
    total = len(metadata)
    included = sum(
        1 for case in metadata.values()
        if case.get("include", True)
    )
    excluded = total - included

    return {
        "total": total,
        "included": included,
        "excluded": excluded
    }


# Read the exercise configuration.
with CONFIG_PATH.open("r", encoding="utf-8") as file:
    config = json.load(file)


# Get file paths from config.json.
solution_path = EXERCISE_DIR / config["files"]["solution"][0]
test_path = EXERCISE_DIR / config["files"]["test"][0]
example_path = EXERCISE_DIR / config["files"]["example"][0]


# Check that all required files exist.
for path in (solution_path, test_path, example_path, TESTS_TOML):
    if not path.is_file():
        raise FileNotFoundError(f"Required file not found: {path}")

    print(f"Found: {path.relative_to(REPO_ROOT)}")


# Read the original metadata from the main branch.
baseline_result = subprocess.run(
    [
        "git",
        "show",
        "main:exercises/practice/ledger/.meta/tests.toml"
    ],
    cwd=REPO_ROOT,
    capture_output=True,
    text=True,
    check=True
)

baseline_metadata = tomllib.loads(baseline_result.stdout)


# Read the updated canonical test metadata.
with TESTS_TOML.open("rb") as file:
    test_cases = tomllib.load(file)


# Calculate original and updated metadata counts.
before_counts = get_metadata_counts(baseline_metadata)
after_counts = get_metadata_counts(test_cases)


# Verify that the selected UUIDs exist in both versions.
for uuid in (EXCLUDED_UUID, REPLACEMENT_UUID):
    assert uuid in baseline_metadata, (
        f"UUID {uuid} is missing from main metadata."
    )
    assert uuid in test_cases, (
        f"UUID {uuid} is missing from updated metadata."
    )


# Verify that every selected UUID has a non-empty rationale.
for uuid in (EXCLUDED_UUID, REPLACEMENT_UUID):
    rationale = test_cases[uuid].get("comment")

    assert isinstance(rationale, str) and rationale.strip(), (
        f"UUID {uuid} must have a non-empty comment rationale."
    )


# Verify the exclusion and replacement relationship.
assert test_cases[EXCLUDED_UUID].get("include") is False, (
    "The original duplicate case must be excluded."
)

assert test_cases[REPLACEMENT_UUID].get("include", True) is True, (
    "The replacement case must remain included."
)

assert test_cases[REPLACEMENT_UUID].get("reimplements") == EXCLUDED_UUID, (
    "The replacement case must identify the excluded UUID it reimplements."
)


# Verify that the metadata counts match the main branch baseline.
# Main already contains this exclusion and replacement relationship.
assert after_counts["total"] == before_counts["total"], (
    "The total number of metadata cases changed."
)

assert after_counts["included"] == before_counts["included"], (
    "The number of included cases differs from main."
)

assert after_counts["excluded"] == before_counts["excluded"], (
    "The number of excluded cases differs from main."
)

print("\nMetadata validation passed.")
print(f"Before: {before_counts}")
print(f"After:  {after_counts}")
print("Both selected UUIDs have non-empty rationales.")


# Calculate paths relative to the exercise directory.
solution_relative = solution_path.relative_to(EXERCISE_DIR)
example_relative = example_path.relative_to(EXERCISE_DIR)
test_relative = test_path.relative_to(EXERCISE_DIR)

ps_test_path = "./" + test_relative.as_posix()
ps_test_path_literal = "'" + ps_test_path.replace("'", "''") + "'"


# Record input information.
inputs = {
    "task": "R09-T001",
    "exercise": str(EXERCISE_DIR.relative_to(REPO_ROOT)),
    "configuration": str(CONFIG_PATH.relative_to(REPO_ROOT)),
    "metadata_file": str(TESTS_TOML.relative_to(REPO_ROOT)),
    "reference_solution": str(example_relative),
    "original_solution": str(solution_relative),
    "test_file": str(test_relative),
    "execution": (
        "Two independent temporary copies: one uses the reference "
        "solution and the other retains the original learner stub."
    ),
    "command": [
        "pwsh",
        "-NoProfile",
        "-Command",
        f"Invoke-Pester -Path {ps_test_path} -PassThru"
    ]
}

with (EVIDENCE_DIR / "inputs.json").open("w", encoding="utf-8") as file:
    json.dump(inputs, file, indent=2)


# PowerShell script that runs Pester and returns a machine-readable summary.
ps_script = r"""
$result = Invoke-Pester -Path __TEST_PATH__ -PassThru

$summary = [pscustomobject]@{
    TotalCount = $result.TotalCount
    FailedCount = $result.FailedCount
    PassedCount = $result.PassedCount
}

Write-Output ("R09_RESULT_JSON=" + ($summary | ConvertTo-Json -Compress))

if ($result.FailedCount -gt 0 -or $result.TotalCount -eq 0) {
    exit 1
}
"""

ps_script = ps_script.replace(
    "__TEST_PATH__",
    ps_test_path_literal
)


# Run Pester on an independent temporary copy.
def run_pester(label, use_reference_solution):
    with tempfile.TemporaryDirectory(
        prefix=f"R09-T001-{label}-"
    ) as temp_dir:

        temp_exercise = Path(temp_dir) / "ledger"

        shutil.copytree(EXERCISE_DIR, temp_exercise)

        temp_solution = temp_exercise / solution_relative

        if use_reference_solution:
            temp_example = temp_exercise / example_relative

            # Replace the solution only in the reference-test copy.
            shutil.copy2(temp_example, temp_solution)

        print(f"\n--- {label} Pester run ---")

        result = subprocess.run(
            ["pwsh", "-NoProfile", "-Command", ps_script],
            cwd=temp_exercise,
            capture_output=True,
            text=True
        )

        print(result.stdout)

        if result.stderr:
            print("--- PowerShell errors ---")
            print(result.stderr)

        # Extract the Pester summary even when PowerShell exits with code 1.
        result_line = next(
            (
                line for line in result.stdout.splitlines()
                if line.startswith("R09_RESULT_JSON=")
            ),
            None
        )

        if result_line is None:
            raise RuntimeError(
                f"{label}: Could not find Pester summary. "
                f"Exit code: {result.returncode}"
            )

        summary = json.loads(result_line.split("=", 1)[1])

        return {
            "total_tests": summary["TotalCount"],
            "passed_tests": summary["PassedCount"],
            "failed_tests": summary["FailedCount"],
            "process_return_code": result.returncode
        }


# First run: reference solution must pass all tests.
reference_result = run_pester(
    "reference",
    use_reference_solution=True
)


# Second run: original learner stub must have at least one failure.
stub_result = run_pester(
    "original-stub",
    use_reference_solution=False
)


# Record tool versions.
python_version = sys.version.split()[0]

powershell_version = subprocess.run(
    ["pwsh", "--version"],
    capture_output=True,
    text=True,
    check=True
).stdout.strip()

pester_version = subprocess.run(
    [
        "pwsh",
        "-NoProfile",
        "-Command",
        "(Get-Module -ListAvailable Pester | "
        "Sort-Object Version -Descending | "
        "Select-Object -First 1 -ExpandProperty Version).ToString()"
    ],
    capture_output=True,
    text=True,
    check=True
).stdout.strip()


# Save expected and actual results.
results = {
    "metadata": {
        "before": before_counts,
        "after": after_counts
    },
    "reference_solution": {
        "expected": {
            "total_tests": 12,
            "failed_tests": 0
        },
        "actual": reference_result
    },
    "original_stub": {
        "expected": {
            "at_least_one_failure": True
        },
        "actual": stub_result
    },
    "status": "passed" if (
        reference_result["total_tests"] == 12
        and reference_result["failed_tests"] == 0
        and reference_result["process_return_code"] == 0
        and stub_result["failed_tests"] > 0
        and after_counts["total"] == before_counts["total"]
        and after_counts["included"] == before_counts["included"]
        and after_counts["excluded"] == before_counts["excluded"]
    ) else "failed"
}

with (EVIDENCE_DIR / "results.json").open("w", encoding="utf-8") as file:
    json.dump(results, file, indent=2)


# Save tool versions.
tool_versions = {
    "Python": python_version,
    "PowerShell": powershell_version,
    "Pester": pester_version,
    "Operating System": platform.platform()
}

with (EVIDENCE_DIR / "tool-versions.txt").open(
    "w", encoding="utf-8"
) as file:
    for tool, version in tool_versions.items():
        file.write(f"{tool}: {version}\n")


# Final assertions.
assert reference_result["total_tests"] == 12, (
    "Reference solution did not run all 12 tests."
)

assert reference_result["failed_tests"] == 0, (
    "Reference solution has failing tests."
)

assert reference_result["process_return_code"] == 0, (
    "Reference solution PowerShell process failed."
)

assert stub_result["failed_tests"] > 0, (
    "Original learner stub unexpectedly passed every test."
)

assert results["status"] == "passed", (
    "One or more checker validations failed."
)

print("\nAll checker validations passed.")
print(
    f"Reference solution: {reference_result['passed_tests']} passed, "
    f"{reference_result['failed_tests']} failed."
)
print(
    f"Original stub: {stub_result['passed_tests']} passed, "
    f"{stub_result['failed_tests']} failed."
)
print(f"Metadata before: {before_counts}")
print(f"Metadata after: {after_counts}")
print("All evidence files generated successfully.")
