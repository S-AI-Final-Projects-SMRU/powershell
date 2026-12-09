
import json
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


# --------------------------------------------------
# 1. Locate repository and evidence folders
# --------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parents[2]

EXERCISE_DIR = (
    REPO_ROOT / "exercises" / "practice" / "perfect-numbers"
)

EVIDENCE_DIR = Path(__file__).resolve().parent

INPUTS_FILE = EVIDENCE_DIR / "inputs.json"
RESULTS_FILE = EVIDENCE_DIR / "results.json"
VERSIONS_FILE = EVIDENCE_DIR / "tool-versions.txt"

EXPECTED_TEST_COUNT = 14


# --------------------------------------------------
# 2. PowerShell micro-examples
# --------------------------------------------------

EXAMPLES = {
    "explicit_return": {
        "code": r'''
function Get-Classification {
    return "perfect"
}

$result = Get-Classification
Write-Output $result
''',
        "expected": ["perfect"]
    },

    "accidental_extra_output": {
        "code": r'''
function Get-Classification {
    "Checking number..."
    return "perfect"
}

$result = Get-Classification
$result
''',
        "expected": [
            "Checking number...",
            "perfect"
        ]
    }
}


# --------------------------------------------------
# 3. Run a child process safely
# --------------------------------------------------

def run_command(command, cwd=None):

    result = subprocess.run(
        command,
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False
    )

    return result


# --------------------------------------------------
# 4. Read file paths from config.json
# --------------------------------------------------

def get_configured_path(config, key):

    files = config.get("files", {})

    configured_files = files.get(key)

    if not configured_files:
        raise ValueError(
            f"Missing '{key}' path in config.json"
        )

    relative_path = Path(configured_files[0])

    if relative_path.is_absolute():
        raise ValueError(
            f"Absolute paths are not allowed: {relative_path}"
        )

    resolved_path = (EXERCISE_DIR / relative_path).resolve()

    if not resolved_path.is_relative_to(EXERCISE_DIR.resolve()):
        raise ValueError(
            f"Configured path escapes the exercise directory: {relative_path}"
        )

    if not resolved_path.is_file():
        raise FileNotFoundError(
            f"Configured file does not exist: {resolved_path}"
        )

    return resolved_path


# --------------------------------------------------
# 5. Run and verify a PowerShell micro-example
# --------------------------------------------------

def check_micro_example(name, example, temp_dir):

    script_path = temp_dir / f"{name}.ps1"

    script_path.write_text(
        example["code"],
        encoding="utf-8"
    )

    process = run_command([
        "pwsh",
        "-NoProfile",
        "-NonInteractive",
        "-File",
        str(script_path)
    ])

    actual_output = process.stdout.splitlines()

    actual_output = [
        line.strip()
        for line in actual_output
    ]

    expected_output = example["expected"]

    passed = (
        process.returncode == 0
        and actual_output == expected_output
    )

    return {
        "return_code": process.returncode,
        "expected": expected_output,
        "actual": actual_output,
        "passed": passed,
        "stderr": process.stderr.strip()
    }


# --------------------------------------------------
# 6. Main checker
# --------------------------------------------------

def main():

    EVIDENCE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    errors = []

    results = {
        "status": "FAILED",
        "checks": {}
    }

    try:

        # Check PowerShell installation.

        pwsh_path = shutil.which("pwsh")

        if pwsh_path is None:
            raise RuntimeError(
                "PowerShell 7 (pwsh) is not installed or not in PATH."
            )

        version_process = run_command([
            "pwsh",
            "--version"
        ])

        if version_process.returncode != 0:
            raise RuntimeError(
                "Could not determine PowerShell version."
            )

        VERSIONS_FILE.write_text(
            f"Python: {platform.python_version()}\n"
            f"Platform: {platform.platform()}\n"
            f"PowerShell: {version_process.stdout.strip()}\n",
            encoding="utf-8"
        )

        # Read exercise configuration.

        config_path = EXERCISE_DIR / ".meta" / "config.json"

        if not config_path.is_file():
            raise FileNotFoundError(
                f"Missing configuration: {config_path}"
            )

        config = json.loads(
            config_path.read_text(encoding="utf-8")
        )

        solution_path = get_configured_path(
            config, "solution"
        )

        test_path = get_configured_path(
            config, "test"
        )

        example_path = get_configured_path(
            config, "example"
        )

        # Save checker inputs.

        inputs = {
            "exercise": "perfect-numbers",
            "solution_path": str(solution_path.relative_to(REPO_ROOT)),
            "test_path": str(test_path.relative_to(REPO_ROOT)),
            "example_path": str(example_path.relative_to(REPO_ROOT)),
            "reference_replacement": True,
            "expected_test_count": EXPECTED_TEST_COUNT,
            "pester_command": "Invoke-Pester -Path <test-path> -PassThru",
            "micro_examples": {
                name: {
                    "code": example["code"],
                    "expected_output": example["expected"]
                }
                for name, example in EXAMPLES.items()
            }
        }

        INPUTS_FILE.write_text(
            json.dumps(inputs, indent=4),
            encoding="utf-8"
        )

        # Create a temporary exercise copy.
        # copytree includes hidden directories and files.

        with tempfile.TemporaryDirectory(
            prefix="perfect-numbers-"
        ) as temporary_directory:

            temp_root = Path(temporary_directory)

            temp_exercise = temp_root / "perfect-numbers"

            shutil.copytree(
                EXERCISE_DIR,
                temp_exercise
            )

            # Resolve copied paths using config.json.

            temp_solution = (
                temp_exercise
                / solution_path.relative_to(EXERCISE_DIR)
            )

            temp_test = (
                temp_exercise
                / test_path.relative_to(EXERCISE_DIR)
            )

            temp_example = (
                temp_exercise
                / example_path.relative_to(EXERCISE_DIR)
            )

            # Replace the learner solution ONLY in the copy.

            shutil.copy2(
                temp_example,
                temp_solution
            )

            print("\nRunning reference implementation tests...")

            # Create a PowerShell runner.

            runner_path = temp_root / "run-pester.ps1"

            runner_code = r'''
param(
    [Parameter(Mandatory = $true)]
    [string]$TestPath
)

$ErrorActionPreference = "Stop"

try {
    Set-Location -LiteralPath (Split-Path -Parent $TestPath)

    $result = Invoke-Pester `
        -Path $TestPath `
        -PassThru `
        -ErrorAction Stop

    $summary = [ordered]@{
        TotalCount = [int]$result.TotalCount
        PassedCount = [int]$result.PassedCount
        FailedCount = [int]$result.FailedCount
    }

    Write-Output (
        "CHECK_RESULT_JSON:" +
        ($summary | ConvertTo-Json -Compress)
    )

    if (
        $summary.FailedCount -gt 0 -or
        $summary.TotalCount -eq 0
    ) {
        exit 1
    }

    exit 0
}
catch {
    [Console]::Error.WriteLine($_.ToString())
    exit 2
}
'''

            runner_path.write_text(
                runner_code,
                encoding="utf-8"
            )

            # Execute Pester.

            pester_process = run_command([
                "pwsh",
                "-NoProfile",
                "-NonInteractive",
                "-File",
                str(runner_path),
                "-TestPath",
                str(temp_test)
            ])

            print(pester_process.stdout)

            # Find the machine-readable test summary.

            summary_line = None

            for line in pester_process.stdout.splitlines():

                if line.startswith("CHECK_RESULT_JSON:"):
                    summary_line = line[
                        len("CHECK_RESULT_JSON:"):
                    ]

            if summary_line is None:

                raise RuntimeError(
                    "Pester did not produce a readable test summary.\n"
                    + pester_process.stderr
                )

            summary = json.loads(summary_line)

            total = summary["TotalCount"]
            passed = summary["PassedCount"]
            failed = summary["FailedCount"]

            results["checks"]["pester"] = {
                "return_code": pester_process.returncode,
                "total_count": total,
                "passed_count": passed,
                "failed_count": failed,
                "expected_total_count": EXPECTED_TEST_COUNT
            }

            print(
                f"Pester: {passed}/{total} passed; "
                f"{failed} failed."
            )

            # Check process return code.

            if pester_process.returncode != 0:
                errors.append(
                    "Pester process returned a non-zero exit code."
                )

            # Check test counts.

            if total == 0:
                errors.append(
                    "Pester executed zero tests."
                )

            if total != EXPECTED_TEST_COUNT:
                errors.append(
                    f"Expected {EXPECTED_TEST_COUNT} tests, "
                    f"but executed {total}."
                )

            if failed > 0:
                errors.append(
                    f"Pester reported {failed} failed tests."
                )

            if passed + failed != total:
                errors.append(
                    "Pester test counts are inconsistent."
                )

            # Run both micro-examples.

            print("\nChecking PowerShell micro-examples...")

            for name, example in EXAMPLES.items():

                example_result = check_micro_example(
                    name,
                    example,
                    temp_root
                )

                results["checks"][name] = example_result

                print(f"\n{name}:")
                print("Expected:", example_result["expected"])
                print("Actual:  ", example_result["actual"])

                if not example_result["passed"]:
                    errors.append(
                        f"Micro-example failed: {name}"
                    )

                else:
                    print("PASS")

        # Temporary directory is automatically removed here.

    except Exception as error:

        errors.append(str(error))

    # Save final evidence, including failures.

    results["status"] = (
        "PASSED" if not errors else "FAILED"
    )

    results["errors"] = errors

    RESULTS_FILE.write_text(
        json.dumps(results, indent=4),
        encoding="utf-8"
    )

    print("\n--------------------------------")
    print("R09-T007 CHECK RESULTS")
    print("--------------------------------")

    if errors:

        for error in errors:
            print("ERROR:", error)

        print("\nCHECK FAILED")
        return 1

    print("\nAll checks passed.")
    print("CHECK PASSED")

    return 0


if __name__ == "__main__":
    sys.exit(main())
