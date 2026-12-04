import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

EXERCISE = ROOT / "exercises" / "practice" / "bob"
CONFIG_PATH = EXERCISE / ".meta" / "config.json"


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def main():
    # Read the exercise configuration.
    with CONFIG_PATH.open("r", encoding="utf-8") as file:
        config = json.load(file)

    # Resolve file paths from config.json.
    solution_rel = config["files"]["solution"][0]
    test_rel = config["files"]["test"][0]
    example_rel = config["files"]["example"][0]

    original_solution = EXERCISE / solution_rel
    original_test = EXERCISE / test_rel
    original_example = EXERCISE / example_rel

    if not original_solution.is_file():
        raise AssertionError("Learner solution not found")
    if not original_test.is_file():
        raise AssertionError("Pester test file not found")

    if not original_example.is_file():
        raise AssertionError("Reference implementation not found")
    original_solution_hash = hashlib.sha256(
        original_solution.read_bytes()
    ).hexdigest()

    with tempfile.TemporaryDirectory(prefix="R09-T002-") as temp:
        temp_root = Path(temp)
        temp_exercise = temp_root / "bob"

        # Copy the complete exercise, including hidden files.
        shutil.copytree(EXERCISE, temp_exercise)

        # Resolve the corresponding paths inside the temporary copy.
        temp_solution = temp_exercise / solution_rel
        temp_test = temp_exercise / test_rel
        temp_example = temp_exercise / example_rel

        # Substitute the reference implementation only in the copy.
        shutil.copy2(temp_example, temp_solution)

        # Create a temporary PowerShell test runner.
        runner = temp_root / "run-tests.ps1"

        runner.write_text(
            r'''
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

    Write-Output (
        "R09_RESULT_JSON:" +
        ($summary | ConvertTo-Json -Compress)
    )

    if ($result.TotalCount -eq 0 -or $result.FailedCount -gt 0) {
        exit 1
    }

    exit 0
}
catch {
    Write-Error $_
    exit 2
}
''',
            encoding="utf-8"
        )

        # Execute PowerShell and capture its output.
        completed = subprocess.run(
            [
                "pwsh",
                "-NoProfile",
                "-File",
                str(runner),
                "-ExercisePath",
                str(temp_exercise),
                "-TestPath",
                str(temp_test)
            ],
            capture_output=True,
            text=True,
            check=False
        )

        print(completed.stdout)

        if completed.stderr:
            print(completed.stderr, file=sys.stderr)

        # Find the test summary printed by PowerShell.
        marker = "R09_RESULT_JSON:"
        summary_lines = [
            line for line in completed.stdout.splitlines()
            if line.startswith(marker)
        ]

        check(
            len(summary_lines) == 1,
            "PowerShell did not return exactly one test summary"
        )

        summary = json.loads(summary_lines[0][len(marker):])

        total = summary["TotalCount"]
        failed = summary["FailedCount"]

        print(f"Executed tests: {total}")
        print(f"Failed tests: {failed}")
        print(f"PowerShell exit code: {completed.returncode}")

        # Verify the results.
        check(total > 0, "Pester executed zero tests")
        check(failed == 0, f"Pester reported {failed} failed tests")
        check(
            completed.returncode == 0,
            f"PowerShell exited with code {completed.returncode}"
        )

        # Verify that the original learner solution was not changed.
    current_solution_hash = hashlib.sha256(
        original_solution.read_bytes()
    ).hexdigest()

    if current_solution_hash != original_solution_hash:
        raise AssertionError("Learner solution was modified")

    print("Original learner solution remains unchanged.")
    print("R09-T002 reference test verification passed.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"CHECK FAILED: {error}", file=sys.stderr)
        sys.exit(1)
