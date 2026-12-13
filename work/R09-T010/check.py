
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EXERCISE = ROOT / "exercises/practice/square-root"
CONFIG_FILE = EXERCISE / ".meta/config.json"
METADATA_FILE = EXERCISE / ".meta/tests.toml"
INPUTS_FILE = ROOT / "work/R09-T010/inputs.json"
RESULTS_FILE = ROOT / "work/R09-T010/results.json"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_config():
    with CONFIG_FILE.open(encoding="utf-8") as file:
        config = json.load(file)

    solution_files = config["files"]["solution"]
    test_files = config["files"]["test"]
    example_files = config["files"]["example"]

    if (
        len(solution_files) != 1
        or len(test_files) != 1
        or len(example_files) != 1
    ):
        raise ValueError(
            "Expected exactly one solution, test, and example file."
        )

    return (
        EXERCISE / solution_files[0],
        EXERCISE / test_files[0],
        EXERCISE / example_files[0],
    )


def run_reference_tests(solution, test, example, inputs, expected_count):
    runner = r'''
param(
    [string]$TestPath,
    [string]$SolutionPath,
    [string]$InputsPath
)

$ErrorActionPreference = "Stop"

try {
    Import-Module Pester -ErrorAction Stop

    Push-Location (Split-Path -Parent $TestPath)

    try {
        $result = Invoke-Pester `
            -Path $TestPath `
            -PassThru `
            -Output None
    }
    finally {
        Pop-Location
    }

    $cases = Get-Content -Raw $InputsPath | ConvertFrom-Json

    . $SolutionPath

    $actualCases = @(
        foreach ($case in $cases.cases) {
            $actual = @(Get-SquareRoot -Radicand ([int]$case.input))

            [ordered]@{
                description = $case.description
                input = $case.input
                expected = $case.expected
                actual = if ($actual.Count -eq 1) {
                    $actual[0]
                }
                else {
                    $actual
                }
                passed = (
                    $actual.Count -eq 1 -and
                    $actual[0] -eq $case.expected
                )
            }
        }
    )

    $summary = [ordered]@{
        total_count = $result.TotalCount
        passed_count = $result.PassedCount
        failed_count = $result.FailedCount
        cases = $actualCases
    }

    Write-Output (
        "R09_RESULT:" +
        ($summary | ConvertTo-Json -Depth 8 -Compress)
    )

    if ($result.TotalCount -eq 0) {
        exit 2
    }

    if ($result.FailedCount -gt 0) {
        exit 1
    }

    if (@($actualCases | Where-Object { -not $_.passed }).Count -gt 0) {
        exit 4
    }

    exit 0
}
catch {
    Write-Error $_
    exit 3
}
'''

    with tempfile.TemporaryDirectory(prefix="r09-t010-") as temporary:
        temporary_path = Path(temporary)
        copied_exercise = temporary_path / "square-root"

        shutil.copytree(EXERCISE, copied_exercise)

        copied_solution = (
            copied_exercise / solution.relative_to(EXERCISE)
        )
        copied_test = copied_exercise / test.relative_to(EXERCISE)
        copied_example = copied_exercise / example.relative_to(EXERCISE)

        shutil.copy2(copied_example, copied_solution)

        copied_inputs = temporary_path / "inputs.json"
        shutil.copy2(INPUTS_FILE, copied_inputs)

        runner_file = temporary_path / "runner.ps1"
        runner_file.write_text(runner, encoding="utf-8")

        command = [
            "pwsh",
            "-NoProfile",
            "-NonInteractive",
            "-File",
            str(runner_file),
            "-TestPath",
            str(copied_test),
            "-SolutionPath",
            str(copied_solution),
            "-InputsPath",
            str(copied_inputs),
        ]

        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=False,
        )

        print(completed.stdout)

        if completed.stderr:
            print(completed.stderr, file=sys.stderr)

        marker = next(
            (
                line[len("R09_RESULT:"):]
                for line in completed.stdout.splitlines()
                if line.startswith("R09_RESULT:")
            ),
            None,
        )

        if marker is None:
            raise RuntimeError(
                "PowerShell did not return test results. "
                f"Child exit code: {completed.returncode}"
            )

        summary = json.loads(marker)
        summary["child_return_code"] = completed.returncode
        summary["expected_test_count"] = expected_count

        return summary


def main():
    original_solution, test, example = load_config()

    required_files = (
        original_solution,
        test,
        example,
        METADATA_FILE,
        INPUTS_FILE,
    )

    for path in required_files:
        if not path.is_file():
            raise FileNotFoundError(f"Required file missing: {path}")

    original_hash = sha256(original_solution)

    with METADATA_FILE.open("rb") as file:
        metadata = tomllib.load(file)

    expected_count = len(metadata)

    with INPUTS_FILE.open(encoding="utf-8") as file:
        inputs = json.load(file)

    cases = inputs["cases"]

    if len(cases) != expected_count:
        raise AssertionError(
            f"Input cases: {len(cases)}; "
            f"metadata cases: {expected_count}"
        )

    summary = run_reference_tests(
        original_solution,
        test,
        example,
        inputs,
        expected_count,
    )

    original_unchanged = sha256(original_solution) == original_hash

    evidence = {
        "exercise": "square-root",
        "expected_test_count": expected_count,
        "actual_test_count": summary["total_count"],
        "passed_count": summary["passed_count"],
        "failed_count": summary["failed_count"],
        "child_return_code": summary["child_return_code"],
        "original_learner_solution_unchanged": original_unchanged,
        "cases": summary["cases"],
    }

    RESULTS_FILE.write_text(
        json.dumps(evidence, indent=2) + "\n",
        encoding="utf-8",
    )

    print("\n--- R09-T010 CHECK SUMMARY ---")
    print(json.dumps(evidence, indent=2))

    if summary["child_return_code"] != 0:
        raise AssertionError(
            "PowerShell child process returned a non-zero exit code."
        )

    if summary["total_count"] == 0:
        raise AssertionError("Pester executed zero tests.")

    if summary["failed_count"] > 0:
        raise AssertionError("Pester reported failed tests.")

    if summary["total_count"] != expected_count:
        raise AssertionError(
            "Not all enabled metadata tests were executed."
        )

    if summary["passed_count"] != expected_count:
        raise AssertionError("Not all expected tests passed.")

    if not all(case["passed"] for case in summary["cases"]):
        raise AssertionError(
            "At least one reference output did not match."
        )

    if not original_unchanged:
        raise AssertionError(
            "The original learner solution was modified."
        )

    print("\nR09-T010: ALL CHECKS PASSED")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(
            f"\nR09-T010 CHECK FAILED: {error}",
            file=sys.stderr,
        )
        sys.exit(1)
