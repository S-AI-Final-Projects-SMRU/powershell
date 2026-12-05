
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

EXERCISE = ROOT / "exercises" / "practice" / "bob"
CONFIG_PATH = EXERCISE / ".meta" / "config.json"
METADATA_CHECK = ROOT / "tools" / "course_checks" / "r09-t002.py"
RESULTS_PATH = ROOT / "work" / "R09-T002" / "results.json"
TOOL_VERSIONS_PATH = ROOT / "work" / "R09-T002" / "tool-versions.txt"


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def get_version(command):
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=False
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Could not get version for: {' '.join(command)}"
        )

    return (result.stdout or result.stderr).strip()


def run_pester(exercise_copy, solution_rel, test_rel, runner):
    test_path = exercise_copy / test_rel

    completed = subprocess.run(
        [
            "pwsh",
            "-NoProfile",
            "-NonInteractive",
            "-File",
            str(runner),
            "-ExercisePath",
            str(exercise_copy),
            "-TestPath",
            str(test_path)
        ],
        capture_output=True,
        text=True,
        check=False
    )

    print(completed.stdout)

    if completed.stderr:
        print(completed.stderr, file=sys.stderr)

    marker = "R09_RESULT_JSON:"
    summary_lines = [
        line for line in completed.stdout.splitlines()
        if line.startswith(marker)
    ]

    check(
        completed.returncode == 0,
        f"PowerShell process failed with exit code {completed.returncode}"
    )

    check(
        len(summary_lines) == 1,
        "PowerShell did not return exactly one valid Pester summary"
    )

    try:
        summary = json.loads(summary_lines[0][len(marker):])
        total = int(summary["TotalCount"])
        failed = int(summary["FailedCount"])
    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as error:
        raise AssertionError(
            f"Invalid Pester result summary: {error}"
        ) from error

    check(total >= 0, "Pester returned an invalid test count")
    check(failed >= 0, "Pester returned an invalid failure count")
    check(failed <= total, "Pester failure count exceeds total tests")

    return {
        "total_count": total,
        "failed_count": failed,
        "passed_count": total - failed,
        "process_exit_code": completed.returncode
    }


def run_metadata_check():
    completed = subprocess.run(
        [sys.executable, str(METADATA_CHECK)],
        capture_output=True,
        text=True,
        check=False,
        cwd=ROOT
    )

    print(completed.stdout)

    if completed.stderr:
        print(completed.stderr, file=sys.stderr)

    check(
        completed.returncode == 0,
        "Metadata-to-test checker failed"
    )

    patterns = {
        "enabled_cases": r"Enabled metadata cases: (\d+)",
        "pester_cases": r"Pester It cases: (\d+)",
        "excluded_cases": r"Excluded metadata cases: (\d+)",
        "describe_blocks": r"Describe blocks: (\d+)"
    }

    counts = {}

    for key, pattern in patterns.items():
        match = re.search(pattern, completed.stdout)
        check(match is not None, f"Missing metadata result: {key}")
        counts[key] = int(match.group(1))

    check(
        counts["enabled_cases"] == counts["pester_cases"],
        "Enabled metadata cases do not match Pester test cases"
    )

    return {
        "status": "passed",
        **counts
    }


def main():
    with CONFIG_PATH.open("r", encoding="utf-8") as file:
        config = json.load(file)

    solution_rel = config["files"]["solution"][0]
    test_rel = config["files"]["test"][0]
    example_rel = config["files"]["example"][0]

    original_solution = EXERCISE / solution_rel
    original_test = EXERCISE / test_rel
    original_example = EXERCISE / example_rel

    check(original_solution.is_file(), "Learner solution not found")
    check(original_test.is_file(), "Pester test file not found")
    check(original_example.is_file(), "Reference implementation not found")
    check(METADATA_CHECK.is_file(), "Metadata checker not found")

    original_hash = sha256(original_solution)

    runner_source = r'''
param(
    [string]$ExercisePath,
    [string]$TestPath
)

$ErrorActionPreference = "Stop"

try {
    Set-Location -LiteralPath $ExercisePath

    $result = Invoke-Pester -Path $TestPath -PassThru

    $summary = [ordered]@{
        TotalCount = $result.TotalCount
        FailedCount = $result.FailedCount
    }

    [Console]::Out.WriteLine(
        "R09_RESULT_JSON:" +
        ($summary | ConvertTo-Json -Compress)
    )

    # A valid Pester run exits successfully even when assertions fail.
    # Python checks the actual test failure count separately.
    exit 0
}
catch {
    [Console]::Error.WriteLine($_)
    exit 2
}
'''

    results = {
        "task": "R09-T002",
        "exercise": "bob",
        "learner_stub_check": {},
        "reference_implementation_check": {},
        "metadata_check": {},
        "learner_solution": {}
    }

    with tempfile.TemporaryDirectory(prefix="R09-T002-") as temp:
        temp_root = Path(temp)

        # Create independent copies for the two test runs.
        stub_copy = temp_root / "bob_stub"
        reference_copy = temp_root / "bob_reference"

        shutil.copytree(EXERCISE, stub_copy)
        shutil.copytree(EXERCISE, reference_copy)

        # Write the PowerShell runner outside both exercise copies.
        runner = temp_root / "run-tests.ps1"
        runner.write_text(runner_source, encoding="utf-8")

        # First run: test the original learner stub.
        print("\n=== Testing original learner stub ===")

        stub_result = run_pester(
            stub_copy,
            solution_rel,
            test_rel,
            runner
        )

        results["learner_stub_check"] = {
            "status": "passed",
            **stub_result,
            "expected": "At least one test failure"
        }

        check(
            stub_result["total_count"] > 0,
            "Learner stub run executed zero tests"
        )

        check(
            stub_result["failed_count"] > 0,
            "Learner solution appears solved; expected at least one failure"
        )

        # Second run: substitute the reference implementation
        # only in the separate temporary copy.
        print("\n=== Testing reference implementation ===")

        reference_solution = reference_copy / solution_rel
        reference_example = reference_copy / example_rel

        shutil.copy2(reference_example, reference_solution)

        reference_result = run_pester(
            reference_copy,
            solution_rel,
            test_rel,
            runner
        )

        results["reference_implementation_check"] = {
            "status": "passed",
            **reference_result,
            "expected": "Zero test failures"
        }

        check(
            reference_result["total_count"] > 0,
            "Reference implementation run executed zero tests"
        )

        check(
            reference_result["failed_count"] == 0,
            "Reference implementation has failing tests"
        )

    # Verify the original learner solution was not modified.
    current_hash = sha256(original_solution)

    unchanged = current_hash == original_hash

    results["learner_solution"] = {
        "status": "passed" if unchanged else "failed",
        "unchanged": unchanged,
        "sha256_before": original_hash,
        "sha256_after": current_hash
    }

    check(unchanged, "Original learner solution was modified")

    # Run and record the metadata-to-test consistency check.
    print("\n=== Testing metadata-to-test mapping ===")

    results["metadata_check"] = run_metadata_check()

    # Record tool versions.
    versions = {
        "Python": get_version(["python3", "--version"]),
        "PowerShell": get_version(["pwsh", "--version"]),
        "Git": get_version(["git", "--version"])
    }

    TOOL_VERSIONS_PATH.write_text(
        "\n".join(f"{name}: {version}" for name, version in versions.items())
        + "\n",
        encoding="utf-8"
    )

    results["tool_versions"] = versions

    # Automatically save the complete verification evidence.
    RESULTS_PATH.write_text(
        json.dumps(results, indent=2) + "\n",
        encoding="utf-8"
    )

    print("\n=== Verification summary ===")
    print(
        f"Learner stub: {stub_result['failed_count']} "
        f"failures out of {stub_result['total_count']} tests"
    )
    print(
        f"Reference: {reference_result['failed_count']} "
        f"failures out of {reference_result['total_count']} tests"
    )
    print("Original learner solution remains unchanged.")
    print(f"Results saved to: {RESULTS_PATH.relative_to(ROOT)}")
    print(f"Tool versions saved to: {TOOL_VERSIONS_PATH.relative_to(ROOT)}")
    print("R09-T002 verification passed.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"CHECK FAILED: {error}", file=sys.stderr)
        sys.exit(1)
