import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


# Find the repository's root directory.
ROOT = Path(__file__).resolve().parents[2]

# Hamming exercise and its configuration.
EXERCISE = ROOT / "exercises" / "practice" / "hamming"
CONFIG_PATH = EXERCISE / ".meta" / "config.json"

# The deliberately introduced mutant.
ORIGINAL_CONDITION = "if ( $first[$i] -ne $second[$i] ) {"
MUTANT_CONDITION = "if ( $first[$i] -eq $second[$i] ) {"

# The existing test that should reject the mutant.
TARGET_TEST_NAME = "single letter identical strands"
TARGET_TEST_ID = "54681314-eee2-439a-9db0-b0636c656156"

# Diagnostic input for the mutant.
DIAGNOSTIC_INPUT = {
    "first_strand": "A",
    "second_strand": "A",
    "expected": 0,
    "mutant_expected": 1,
    "rejecting_test": TARGET_TEST_NAME,
    "metadata_test_id": TARGET_TEST_ID,
}


def check(condition, message):
    """Stop the checker when a required condition is not satisfied."""
    if not condition:
        raise AssertionError(message)


def sha256_file(path):
    """Calculate a file's SHA-256 hash."""
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(65536), b""):
            digest.update(chunk)

    return digest.hexdigest()


def get_version(command):
    """Run a version command and return its output."""
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=False,
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Version command failed: {' '.join(command)}\n"
            f"{result.stderr}"
        )

    return (result.stdout or result.stderr).strip()


def get_configured_file(config, file_type):
    """Resolve the first file configured for the requested file type."""
    files = config.get("files", {}).get(file_type, [])

    check(
        isinstance(files, list) and len(files) > 0,
        f"No file configured for '{file_type}' in {CONFIG_PATH}",
    )

    path = EXERCISE / files[0]

    check(
        path.is_file(),
        f"Configured {file_type} file does not exist: {path}",
    )

    return path


def create_pester_runner(path):
    """Create a PowerShell script that runs Pester and reports its results."""

    runner = r"""
param(
    [Parameter(Mandatory = $true)]
    [string]$TestPath
)

try {
    $result = Invoke-Pester -Path $TestPath -PassThru

    if ($null -eq $result) {
        throw "Invoke-Pester did not return a result."
    }

    $failedNames = @()

    if ($null -ne $result.Failed) {
        foreach ($test in @($result.Failed)) {
            $name = ""

            if ($test -is [string]) {
                $name = $test
            }
            else {
                if ($test.PSObject.Properties.Name -contains "Name") {
                    $name = [string]$test.Name
                }

                if (
                    [string]::IsNullOrWhiteSpace($name) -and
                    $test.PSObject.Properties.Name -contains "ExpandedName"
                ) {
                    $name = [string]$test.ExpandedName
                }
            }

            if (-not [string]::IsNullOrWhiteSpace($name)) {
                $failedNames += $name
            }
        }
    }

    $payload = [ordered]@{
        TotalCount = [int]$result.TotalCount
        PassedCount = [int]$result.PassedCount
        FailedCount = [int]$result.FailedCount
        FailedTests = @($failedNames)
    }

    Write-Output (
        "R09_RESULT_JSON:" +
        ($payload | ConvertTo-Json -Compress -Depth 8)
    )

    exit 0
}
catch {
    Write-Error $_
    exit 1
}
"""

    path.write_text(runner, encoding="utf-8")


def run_pester(test_path, exercise_copy, runner_path):
    """Run the configured Pester tests inside a temporary exercise copy."""

    command = [
        "pwsh",
        "-NoLogo",
        "-NoProfile",
        "-File",
        str(runner_path),
        "-TestPath",
        str(test_path),
    ]

    process = subprocess.run(
        command,
        cwd=exercise_copy,
        capture_output=True,
        text=True,
        check=False,
    )

    output = (process.stdout or "") + "\n" + (process.stderr or "")

    check(
        process.returncode == 0,
        "PowerShell/Pester process failed.\n"
        f"Exit code: {process.returncode}\n"
        f"Output:\n{output}",
    )

    marker = "R09_RESULT_JSON:"
    result_line = None

    for line in output.splitlines():
        if marker in line:
            result_line = line.split(marker, 1)[1].strip()

    check(
        result_line is not None,
        "Pester result marker was not found.\n"
        f"Output:\n{output}",
    )

    result = json.loads(result_line)

    check(
        result["TotalCount"] > 0,
        "Pester executed zero tests.",
    )

    return result


def copy_exercise(destination):
    """Copy the complete exercise, including hidden metadata files."""
    shutil.copytree(EXERCISE, destination)
    return destination


def install_reference_implementation(
    exercise_copy,
    solution_relative_path,
    example_path,
):
    """Replace the solution only inside a temporary exercise copy."""
    solution_copy = exercise_copy / solution_relative_path

    shutil.copy2(example_path, solution_copy)

    return solution_copy


def create_mutant(solution_copy):
    """Change the comparison condition in the temporary reference copy."""

    source = solution_copy.read_text(encoding="utf-8")

    occurrences = source.count(ORIGINAL_CONDITION)

    check(
        occurrences == 1,
        "Expected to find the original comparison condition exactly once "
        f"in the temporary reference copy, but found {occurrences}. "
        "No mutation was made.",
    )

    mutant_source = source.replace(
        ORIGINAL_CONDITION,
        MUTANT_CONDITION,
        1,
    )

    solution_copy.write_text(mutant_source, encoding="utf-8")


def save_json(path, data):
    """Save evidence as readable JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)

    path.write_text(
        json.dumps(data, indent=4) + "\n",
        encoding="utf-8",
    )


def main():
    evidence_directory = ROOT / "work" / "R09-T003" / "evidence"

    results = {
        "task": "R09-T003",
        "exercise": "hamming",
        "checks": {},
    }

    # Confirm the exercise and configuration exist.
    check(EXERCISE.is_dir(), f"Exercise directory not found: {EXERCISE}")
    check(CONFIG_PATH.is_file(), f"Configuration not found: {CONFIG_PATH}")

    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))

    solution_path = get_configured_file(config, "solution")
    test_path = get_configured_file(config, "test")
    example_path = get_configured_file(config, "example")

    solution_relative_path = solution_path.relative_to(EXERCISE)
    test_relative_path = test_path.relative_to(EXERCISE)

    original_solution_hash = sha256_file(solution_path)

    # Record the diagnostic input used to expose the mutant.
    save_json(
        evidence_directory / "inputs.json",
        {
            "diagnostic_input": DIAGNOSTIC_INPUT,
            "test_file": str(test_relative_path),
            "mutation": {
                "original_condition": ORIGINAL_CONDITION,
                "mutant_condition": MUTANT_CONDITION,
            },
        },
    )

    # Record the tool versions.
    python_version = sys.version.split()[0]
    powershell_version = get_version(["pwsh", "--version"])

    pester_version = get_version(
        [
            "pwsh",
            "-NoLogo",
            "-NoProfile",
            "-Command",
            (
                "$module = Get-Module Pester -ListAvailable | "
                "Sort-Object Version -Descending | "
                "Select-Object -First 1; "
                "if ($null -eq $module) { "
                "throw 'Pester is not installed.' "
                "}; "
                "$module.Version.ToString()"
            ),
        ]
    )

    evidence_directory.mkdir(parents=True, exist_ok=True)

    tool_versions = (
        f"Python: {python_version}\n"
        f"PowerShell: {powershell_version}\n"
        f"Pester: {pester_version}\n"
    )

    (evidence_directory / "tool-versions.txt").write_text(
        tool_versions,
        encoding="utf-8",
    )

    try:
        with tempfile.TemporaryDirectory(
            prefix="r09-t003-hamming-"
        ) as temporary_directory:

            temporary_root = Path(temporary_directory)

            runner_path = temporary_root / "run-pester.ps1"
            create_pester_runner(runner_path)

            # 1. Run the learner's existing implementation.
            learner_copy = copy_exercise(
                temporary_root / "learner"
            )

            learner_test = learner_copy / test_relative_path

            learner_result = run_pester(
                learner_test,
                learner_copy,
                runner_path,
            )

            check(
                learner_result["FailedCount"] > 0,
                "The learner implementation unexpectedly passed every test. "
                "The learner stub may have been changed.",
            )

            results["checks"]["learner_stub"] = {
                "status": "passed",
                "meaning": "The learner implementation remains unsolved.",
                "pester": learner_result,
            }

            # 2. Run the original reference implementation.
            original_copy = copy_exercise(
                temporary_root / "original-reference"
            )

            original_solution_copy = install_reference_implementation(
                original_copy,
                solution_relative_path,
                example_path,
            )

            original_test = original_copy / test_relative_path

            original_result = run_pester(
                original_test,
                original_copy,
                runner_path,
            )

            check(
                original_result["FailedCount"] == 0,
                "The original reference implementation failed one or more "
                f"tests: {original_result['FailedTests']}",
            )

            results["checks"]["original_reference"] = {
                "status": "passed",
                "pester": original_result,
            }

            # 3. Create a separate temporary copy for the mutant.
            mutant_copy = copy_exercise(
                temporary_root / "mutant-reference"
            )

            mutant_solution_copy = install_reference_implementation(
                mutant_copy,
                solution_relative_path,
                example_path,
            )

            create_mutant(mutant_solution_copy)

            mutant_test = mutant_copy / test_relative_path

            mutant_result = run_pester(
                mutant_test,
                mutant_copy,
                runner_path,
            )

            check(
                mutant_result["FailedCount"] > 0,
                "The deliberate mutant passed every test. "
                "The test suite did not reject the mutation.",
            )

            failed_test_names = mutant_result["FailedTests"]

            target_rejected = any(
                TARGET_TEST_NAME in name
                for name in failed_test_names
            )

            check(
                target_rejected,
                "The mutant was rejected, but the expected existing test "
                f"'{TARGET_TEST_NAME}' was not found among the failed tests. "
                f"Failed tests reported: {failed_test_names}",
            )

            results["checks"]["mutant_reference"] = {
                "status": "passed",
                "meaning": "The existing test suite rejected the deliberate mutant.",
                "mutation": {
                    "original_condition": ORIGINAL_CONDITION,
                    "mutant_condition": MUTANT_CONDITION,
                },
                "diagnostic_input": DIAGNOSTIC_INPUT,
                "expected_rejecting_test": TARGET_TEST_NAME,
                "metadata_test_id": TARGET_TEST_ID,
                "pester": mutant_result,
            }

        # Confirm that the actual learner solution was not modified.
        final_solution_hash = sha256_file(solution_path)

        check(
            original_solution_hash == final_solution_hash,
            "The learner solution changed while the checker was running.",
        )

        results["working_tree_protection"] = {
            "status": "passed",
            "learner_solution_unchanged": True,
            "sha256_before": original_solution_hash,
            "sha256_after": final_solution_hash,
        }

        results["overall_status"] = "passed"

        save_json(
            evidence_directory / "results.json",
            results,
        )

        print("R09-T003 CHECK PASSED")
        print(
            "Learner stub failed tests as expected: "
            f"{results['checks']['learner_stub']['pester']['FailedCount']}"
        )
        print(
            "Original reference tests passed: "
            f"{results['checks']['original_reference']['pester']['PassedCount']}"
        )
        print(
            "Mutant tests failed as expected: "
            f"{results['checks']['mutant_reference']['pester']['FailedCount']}"
        )
        print(
            "Expected rejecting test found: "
            f"{TARGET_TEST_NAME}"
        )
        print("Learner solution remained unchanged.")
        print(f"Evidence saved in: {evidence_directory}")

    except Exception as error:
        results["overall_status"] = "failed"
        results["error"] = str(error)

        save_json(
            evidence_directory / "results.json",
            results,
        )

        print(f"R09-T003 CHECK FAILED: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
