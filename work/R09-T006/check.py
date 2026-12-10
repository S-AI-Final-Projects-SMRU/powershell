
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


# --------------------------------------------------
# Paths
# --------------------------------------------------

TASK_DIR = Path(__file__).resolve().parent
REPO_DIR = TASK_DIR.parents[1]

EXERCISE_DIR = REPO_DIR / "exercises" / "practice" / "flower-field"
CONFIG_PATH = EXERCISE_DIR / ".meta" / "config.json"

ALTERNATIVE_PATH = TASK_DIR / "FlowerField.alternative.ps1"

INPUTS_PATH = TASK_DIR / "inputs.json"
RESULTS_PATH = TASK_DIR / "results.json"
VERSIONS_PATH = TASK_DIR / "tool-versions.txt"


# --------------------------------------------------
# Read exercise configuration
# --------------------------------------------------

with CONFIG_PATH.open("r", encoding="utf-8") as file:
    config = json.load(file)

solution_relative = config["files"]["solution"][0]
test_relative = config["files"]["test"][0]
example_relative = config["files"]["example"][0]

test_source = EXERCISE_DIR / test_relative
reference_source = EXERCISE_DIR / example_relative

for required_path in (
    test_source,
    reference_source,
    ALTERNATIVE_PATH,
):
    if not required_path.is_file():
        raise FileNotFoundError(
            f"Required file not found: {required_path}"
        )


# Count the static Pester test declarations.
test_text = test_source.read_text(encoding="utf-8")
expected_test_count = len(
    re.findall(r"(?m)^\s*It\s+", test_text)
)

if expected_test_count == 0:
    raise RuntimeError("No Pester test declarations were found.")


# --------------------------------------------------
# Record tool versions
# --------------------------------------------------

python_version = subprocess.run(
    ["python3", "--version"],
    capture_output=True,
    text=True,
    check=True,
).stdout.strip()

powershell_version = subprocess.run(
    ["pwsh", "--version"],
    capture_output=True,
    text=True,
    check=True,
).stdout.strip()

pester_command = (
    "$module = Get-Module -ListAvailable Pester | "
    "Sort-Object Version -Descending | "
    "Select-Object -First 1; "
    "if (-not $module) { throw 'Pester is not installed.' }; "
    "$module.Version.ToString()"
)

pester_version = subprocess.run(
    ["pwsh", "-NoProfile", "-Command", pester_command],
    capture_output=True,
    text=True,
    check=True,
).stdout.strip()

VERSIONS_PATH.write_text(
    f"{python_version}\n"
    f"{powershell_version}\n"
    f"Pester: {pester_version}\n",
    encoding="utf-8",
)


# --------------------------------------------------
# Inputs evidence
# --------------------------------------------------

inputs = {
    "exercise": "flower-field",
    "configuration": str(CONFIG_PATH.relative_to(REPO_DIR)),
    "solution_path": solution_relative,
    "test_path": test_relative,
    "reference_path": example_relative,
    "alternative_path": str(
        ALTERNATIVE_PATH.relative_to(REPO_DIR)
    ),
    "expected_test_count": expected_test_count,
    "implementations": ["reference", "alternative"],
    "test_command": "Invoke-Pester -Path <test-file> -PassThru",
    "temporary_copies_include_hidden_files": True,
    "working_tree_solution_is_modified": False,
}

INPUTS_PATH.write_text(
    json.dumps(inputs, indent=2) + "\n",
    encoding="utf-8",
)


# --------------------------------------------------
# Run Pester against a temporary exercise copy
# --------------------------------------------------

def run_pester(implementation_name, implementation_source):
    with tempfile.TemporaryDirectory(
        prefix=f"R09-T006-{implementation_name}-"
    ) as temporary_directory:

        temporary_exercise = (
            Path(temporary_directory) / "flower-field"
        )

        # copytree includes hidden files and directories.
        shutil.copytree(EXERCISE_DIR, temporary_exercise)

        # Replace only the solution in the temporary copy.
        temporary_solution = (
            temporary_exercise / solution_relative
        )

        shutil.copy2(
            implementation_source,
            temporary_solution,
        )

        powershell_script = r"""
$ErrorActionPreference = 'Stop'

Import-Module Pester -ErrorAction Stop

Set-Location -LiteralPath $env:R09_EXERCISE_DIR

$testPath = Join-Path `
    $env:R09_EXERCISE_DIR `
    $env:R09_TEST_RELATIVE

$result = Invoke-Pester -Path $testPath -PassThru

$summary = [ordered]@{
    PassedCount = [int]$result.PassedCount
    FailedCount = [int]$result.FailedCount
    TotalCount  = [int]$result.TotalCount
}

Write-Output (
    "R09_RESULT:" + ($summary | ConvertTo-Json -Compress)
)

if ([int]$result.FailedCount -gt 0) {
    exit 1
}

if ([int]$result.TotalCount -eq 0) {
    exit 1
}
"""

        environment = dict(__import__("os").environ)
        environment["R09_EXERCISE_DIR"] = str(
            temporary_exercise
        )
        environment["R09_TEST_RELATIVE"] = test_relative

        completed = subprocess.run(
            [
                "pwsh",
                "-NoProfile",
                "-Command",
                powershell_script,
            ],
            capture_output=True,
            text=True,
            env=environment,
        )

        # Find the machine-readable Pester summary.
        summary = None

        for line in completed.stdout.splitlines():
            if line.startswith("R09_RESULT:"):
                summary = json.loads(
                    line.removeprefix("R09_RESULT:")
                )

        if summary is None:
            raise RuntimeError(
                f"{implementation_name}: Pester summary "
                f"was not produced.\n"
                f"STDOUT:\n{completed.stdout}\n"
                f"STDERR:\n{completed.stderr}"
            )

        result = {
            "implementation": implementation_name,
            "return_code": completed.returncode,
            "passed_count": summary["PassedCount"],
            "failed_count": summary["FailedCount"],
            "total_count": summary["TotalCount"],
            "expected_test_count": expected_test_count,
        }

        # Check the process exit code and test counts.
        if completed.returncode != 0:
            raise RuntimeError(
                f"{implementation_name}: Pester exited "
                f"with code {completed.returncode}.\n"
                f"{completed.stdout}\n{completed.stderr}"
            )

        if summary["FailedCount"] > 0:
            raise RuntimeError(
                f"{implementation_name}: "
                f"{summary['FailedCount']} tests failed."
            )

        if summary["TotalCount"] == 0:
            raise RuntimeError(
                f"{implementation_name}: No tests ran."
            )

        if summary["TotalCount"] != expected_test_count:
            raise RuntimeError(
                f"{implementation_name}: Expected "
                f"{expected_test_count} tests, but "
                f"{summary['TotalCount']} ran."
            )

        return result


# --------------------------------------------------
# Compare both implementations
# --------------------------------------------------

results = {
    "exercise": "flower-field",
    "expected_test_count": expected_test_count,
    "runs": [],
}

reference_result = run_pester(
    "reference",
    reference_source,
)
results["runs"].append(reference_result)

alternative_result = run_pester(
    "alternative",
    ALTERNATIVE_PATH,
)
results["runs"].append(alternative_result)

results["all_checks_passed"] = True

RESULTS_PATH.write_text(
    json.dumps(results, indent=2) + "\n",
    encoding="utf-8",
)

print(json.dumps(results, indent=2))
print("\nALL CHECKS PASSED!")
