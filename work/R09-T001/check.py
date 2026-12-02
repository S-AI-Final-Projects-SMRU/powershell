
import json
import shutil
import subprocess
import tempfile
import platform
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

EXERCISE_DIR = REPO_ROOT / "exercises" / "practice" / "ledger"
CONFIG_PATH = EXERCISE_DIR / ".meta" / "config.json"
EVIDENCE_DIR = REPO_ROOT / "work" / "R09-T001" / "evidence"
EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)


# Read the exercise configuration.
with CONFIG_PATH.open("r", encoding="utf-8") as file:
    config = json.load(file)

# Get file paths from config.json.
solution_path = EXERCISE_DIR / config["files"]["solution"][0]
test_path = EXERCISE_DIR / config["files"]["test"][0]
example_path = EXERCISE_DIR / config["files"]["example"][0]

# Check that all required files exist.
for path in (solution_path, test_path, example_path):
    if not path.is_file():
        raise FileNotFoundError(f"Required file not found: {path}")

    print(f"Found: {path.relative_to(REPO_ROOT)}")

# Calculate paths relative to the exercise directory.
solution_relative = solution_path.relative_to(EXERCISE_DIR)
example_relative = example_path.relative_to(EXERCISE_DIR)
test_relative = test_path.relative_to(EXERCISE_DIR)
inputs = {
    "task": "R09-T001",
    "exercise": str(EXERCISE_DIR.relative_to(REPO_ROOT)),
    "configuration": str(CONFIG_PATH.relative_to(REPO_ROOT)),
    "solution_used": str(example_relative),
    "test_file": str(test_relative),
    "execution": "Temporary copy of the exercise; reference solution replaces solution only in the temporary copy.",
    "command": [
        "pwsh",
        "-NoProfile",
        "-Command",
        "Invoke-Pester -Path ./Ledger.tests.ps1 -PassThru"
]
}

with (EVIDENCE_DIR / "inputs.json").open("w", encoding="utf-8") as file:
    json.dump(inputs, file, indent=2)

# Prepare the test path for PowerShell.
ps_test_path = "./" + test_relative.as_posix()
ps_test_path_literal = "'" + ps_test_path.replace("'", "''") + "'"

# Create a temporary copy of the exercise.
with tempfile.TemporaryDirectory(prefix="R09-T001-") as temp_dir:
    temp_exercise = Path(temp_dir) / "ledger"

    shutil.copytree(EXERCISE_DIR, temp_exercise)

    temp_solution = temp_exercise / solution_relative
    temp_example = temp_exercise / example_relative

    # Replace the learner solution only in the temporary copy.
    shutil.copy2(temp_example, temp_solution)

    # Run Pester and return its test summary.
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

    # Execute PowerShell.
    result = subprocess.run(
        ["pwsh", "-NoProfile", "-Command", ps_script],
        cwd=temp_exercise,
        capture_output=True,
        text=True
    )

    print("\n--- Pester output ---")
    print(result.stdout)

    if result.stderr:
        print("--- PowerShell errors ---")
        print(result.stderr)

    # Check the PowerShell process exit code.
    if result.returncode != 0:
        raise SystemExit("Pester execution failed.")

    # Extract the Pester summary.
    result_line = next(
        (
            line for line in result.stdout.splitlines()
            if line.startswith("R09_RESULT_JSON=")
        ),
        None
    )

    if result_line is None:
        raise SystemExit("Could not find Pester test summary.")

    summary = json.loads(result_line.split("=", 1)[1])
    results = {
        "expected": {
            "total_tests": 12,
            "failed_tests": 0
        },
        "actual": {
            "total_tests": summary["TotalCount"],
            "passed_tests": summary["PassedCount"],
            "failed_tests": summary["FailedCount"]
        },
        "status": "passed" if (
            summary["FailedCount"] == 0
            and summary["TotalCount"] == 12
        ) else "failed"
    }

    with (EVIDENCE_DIR / "results.json").open("w", encoding="utf-8") as file:
        json.dump(results, file, indent=2)


    # Check the reported test counts.
    if summary["FailedCount"] > 0 or summary["TotalCount"] != 12:
        raise SystemExit("Pester reported failed or unexpected test count.")

    print("Pester tests completed successfully.")
    print(f"Total: {summary['TotalCount']}")
    print(f"Passed: {summary['PassedCount']}")
    print(f"Failed: {summary['FailedCount']}")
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
            "(Get-Module -ListAvailable Pester | Sort-Object Version -Descending | Select-Object -First 1 -ExpandProperty Version).ToString()"
        ],
        capture_output=True,
        text=True,
        check=True
    ).stdout.strip()

    tool_versions = {
        "Python": python_version,
        "PowerShell": powershell_version,
        "Pester": pester_version,
        "Operating System": platform.platform()
    }

    with (EVIDENCE_DIR / "tool-versions.txt").open("w", encoding="utf-8") as file:
        for tool, version in tool_versions.items():
            file.write(f"{tool}: {version}\n")

    print("All evidence files generated successfully.")

    print("Temporary exercise created successfully.")
    print(f"Temporary solution: {temp_solution}")
