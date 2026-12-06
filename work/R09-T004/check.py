import hashlib
import json
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EXERCISE = ROOT / "exercises" / "practice" / "reverse-string"
CONFIG_PATH = EXERCISE / ".meta" / "config.json"
TASK_DIR = ROOT / "work" / "R09-T004"

CASES = [
    "",
    "PowerShell",
    "robot",
    "Ramen",
    "I'm hungry!",
    "racecar",
    "drawer",
    "子猫",
]


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def run_command(command, cwd=ROOT):
    return subprocess.run(
        command,
        cwd=cwd,
        text=True,
        capture_output=True,
        check=False,
    )


def sha256_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def powershell_quote(value):
    return "'" + str(value).replace("'", "''") + "'"


def prepare_temporary_exercise(destination, reference_text, solution_path, test_path):
    shutil.copytree(EXERCISE, destination, dirs_exist_ok=True)

    # Substitute the reference implementation only inside the temporary copy.
    copied_solution = destination / solution_path
    copied_solution.parent.mkdir(parents=True, exist_ok=True)
    copied_solution.write_text(reference_text, encoding="utf-8")

    # Enable only the wide-characters test in the temporary copy.
    copied_test = destination / test_path
    test_text = copied_test.read_text(encoding="utf-8")

    original_test_line = 'It "wide characters" -Skip {'
    enabled_test_line = 'It "wide characters" {'

    require(
        test_text.count(original_test_line) == 1,
        "Could not find exactly one skipped wide-characters test.",
    )

    test_text = test_text.replace(
        original_test_line,
        enabled_test_line,
        1,
    )
    copied_test.write_text(test_text, encoding="utf-8")


def run_pester(temporary_exercise, test_path, runner_directory, label):
    result_path = runner_directory / f"{label}-pester-results.json"
    runner_path = runner_directory / f"{label}-pester-runner.ps1"

    runner_code = f"""
$ErrorActionPreference = 'Stop'

Import-Module Pester -ErrorAction Stop

$result = Invoke-Pester `
    -Path {powershell_quote(temporary_exercise / test_path)} `
    -PassThru

$summary = [ordered]@{{
    TotalCount = [int]$result.TotalCount
    PassedCount = [int]$result.PassedCount
    FailedCount = [int]$result.FailedCount
    SkippedCount = [int]$result.SkippedCount
}}

$summary | ConvertTo-Json -Compress |
    Set-Content -LiteralPath {powershell_quote(result_path)} -Encoding utf8

if ($summary.FailedCount -gt 0 -or $summary.TotalCount -eq 0) {{
    exit 1
}}
"""

    runner_path.write_text(runner_code, encoding="utf-8")

    process = run_command(
        ["pwsh", "-NoLogo", "-NoProfile", "-File", str(runner_path)],
        cwd=temporary_exercise,
    )

    require(
        result_path.exists(),
        f"{label}: Pester did not produce its results file.\n"
        f"PowerShell output:\n{process.stdout}\n{process.stderr}",
    )

    summary = json.loads(result_path.read_text(encoding="utf-8-sig"))

    return {
        "summary": summary,
        "return_code": process.returncode,
        "stdout": process.stdout,
        "stderr": process.stderr,
    }


def run_behavior_check(temporary_exercise, solution_path, runner_directory, label):
    result_path = runner_directory / f"{label}-behavior.json"
    runner_path = runner_directory / f"{label}-behavior-runner.ps1"

    cases_json = json.dumps(CASES, ensure_ascii=False)
    cases_ps = "@(" + ", ".join(
        powershell_quote(case) for case in CASES
    ) + ")"

    runner_code = f"""
$ErrorActionPreference = 'Stop'

. {powershell_quote(temporary_exercise / solution_path)}

$cases = {cases_ps}

$outputs = foreach ($inputText in $cases) {{
    $outputText = Get-ReverseString -Forward $inputText

    [pscustomobject]@{{
        input = $inputText
        output = [string]$outputText
    }}
}}

ConvertTo-Json -InputObject @($outputs) -Compress |
    Set-Content -LiteralPath {powershell_quote(result_path)} -Encoding utf8
"""

    runner_path.write_text(runner_code, encoding="utf-8")

    process = run_command(
        ["pwsh", "-NoLogo", "-NoProfile", "-File", str(runner_path)],
        cwd=temporary_exercise,
    )

    require(
        process.returncode == 0,
        f"{label}: behavior check failed.\n"
        f"PowerShell output:\n{process.stdout}\n{process.stderr}",
    )

    require(
        result_path.exists(),
        f"{label}: behavior check did not produce its results file.",
    )

    return json.loads(result_path.read_text(encoding="utf-8-sig"))


def main():
    require(CONFIG_PATH.exists(), f"Missing configuration: {CONFIG_PATH}")

    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))

    solution_relative = Path(config["files"]["solution"][0])
    test_relative = Path(config["files"]["test"][0])
    example_relative = Path(config["files"]["example"][0])

    solution_path = solution_relative
    test_path = test_relative
    example_path = example_relative

    learner_solution = EXERCISE / solution_path
    current_reference = EXERCISE / example_path

    require(learner_solution.exists(), "Learner solution file is missing.")
    require(current_reference.exists(), "Reference implementation is missing.")

    learner_hash_before = sha256_file(learner_solution)

    # Retrieve the original reference implementation from the task's base branch.
    baseline_command = run_command([
        "git",
        "show",
        f"main:{(EXERCISE / example_path).relative_to(ROOT).as_posix()}",
    ])

    require(
        baseline_command.returncode == 0,
        "Could not retrieve the original reference from local main.\n"
        + baseline_command.stderr,
    )

    baseline_reference = baseline_command.stdout
    updated_reference = current_reference.read_text(encoding="utf-8")

    require(
        baseline_reference != updated_reference,
        "The current reference implementation does not differ from main.",
    )

    inputs = {
        "task": "R09-T004",
        "exercise": "reverse-string",
        "base_branch": "main",
        "solution_path": str(EXERCISE / solution_path),
        "test_path": str(EXERCISE / test_path),
        "example_path": str(current_reference),
        "behavior_inputs": CASES,
        "enabled_optional_test": "wide characters",
        "other_optional_tests_remain_skipped": True,
        "learner_solution_sha256_before": learner_hash_before,
        "baseline_reference_source": "git show main:"
        + (EXERCISE / example_path).relative_to(ROOT).as_posix(),
    }

    TASK_DIR.mkdir(parents=True, exist_ok=True)
    (TASK_DIR / "inputs.json").write_text(
        json.dumps(inputs, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    with tempfile.TemporaryDirectory(prefix="r09-t004-") as temporary_root:
        temporary_root = Path(temporary_root)

        baseline_directory = temporary_root / "baseline"
        updated_directory = temporary_root / "updated"
        runner_directory = temporary_root / "runners"
        runner_directory.mkdir()

        prepare_temporary_exercise(
            baseline_directory,
            baseline_reference,
            solution_path,
            test_path,
        )

        prepare_temporary_exercise(
            updated_directory,
            updated_reference,
            solution_path,
            test_path,
        )

        baseline_pester = run_pester(
            baseline_directory,
            test_path,
            runner_directory,
            "baseline",
        )

        updated_pester = run_pester(
            updated_directory,
            test_path,
            runner_directory,
            "updated",
        )

        baseline_behavior = run_behavior_check(
            baseline_directory,
            solution_path,
            runner_directory,
            "baseline",
        )

        updated_behavior = run_behavior_check(
            updated_directory,
            solution_path,
            runner_directory,
            "updated",
        )

    learner_hash_after = sha256_file(learner_solution)

    baseline_summary = baseline_pester["summary"]
    updated_summary = updated_pester["summary"]

    baseline_executed = (
        baseline_summary["PassedCount"] + baseline_summary["FailedCount"]
    )
    updated_executed = (
        updated_summary["PassedCount"] + updated_summary["FailedCount"]
    )

    results = {
        "task": "R09-T004",
        "baseline": {
            "pester": baseline_pester,
            "behavior_outputs": baseline_behavior,
            "executed_test_count": baseline_executed,
        },
        "updated": {
            "pester": updated_pester,
            "behavior_outputs": updated_behavior,
            "executed_test_count": updated_executed,
        },
        "checks": {
            "baseline_pester_passed": (
                baseline_summary["FailedCount"] == 0
                and baseline_summary["TotalCount"] > 0
                and baseline_pester["return_code"] == 0
            ),
            "updated_pester_passed": (
                updated_summary["FailedCount"] == 0
                and updated_summary["TotalCount"] > 0
                and updated_pester["return_code"] == 0
            ),
            "baseline_executed_eight_cases": baseline_executed == 8,
            "updated_executed_eight_cases": updated_executed == 8,
            "behavior_outputs_match": baseline_behavior == updated_behavior,
            "learner_solution_unchanged": (
                learner_hash_before == learner_hash_after
            ),
        },
    }

    (TASK_DIR / "results.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    powershell_version = run_command(["pwsh", "--version"])
    pester_version = run_command([
        "pwsh",
        "-NoProfile",
        "-Command",
        "(Get-Module Pester -ListAvailable | "
        "Sort-Object Version -Descending | "
        "Select-Object -First 1).Version.ToString()",
    ])

    versions = [
        f"Python: {sys.version.split()[0]}",
        f"Platform: {platform.platform()}",
        f"PowerShell: {powershell_version.stdout.strip()}",
        f"Pester: {pester_version.stdout.strip()}",
    ]

    (TASK_DIR / "tool-versions.txt").write_text(
        "\n".join(versions) + "\n",
        encoding="utf-8",
    )

    require(
        baseline_pester["return_code"] == 0,
        "Baseline Pester process returned a non-zero exit code.",
    )
    require(
        updated_pester["return_code"] == 0,
        "Updated Pester process returned a non-zero exit code.",
    )

    for label, summary in (
        ("Baseline", baseline_summary),
        ("Updated", updated_summary),
    ):
        require(
            summary["TotalCount"] > 0,
            f"{label}: Pester discovered zero tests.",
        )
        require(
            summary["FailedCount"] == 0,
            f"{label}: {summary['FailedCount']} test(s) failed.",
        )

    require(
        baseline_executed == 8 and updated_executed == 8,
        "Expected exactly 8 executed cases in both runs.",
    )
    require(
        baseline_behavior == updated_behavior,
        "Original and updated implementations produced different outputs.",
    )
    require(
        learner_hash_before == learner_hash_after,
        "The learner solution changed during the checker run.",
    )

    print("R09-T004 CHECK PASSED")
    print(f"Baseline tests executed: {baseline_executed}")
    print(f"Updated tests executed: {updated_executed}")
    print("Baseline and updated Pester tests passed.")
    print("Original and updated behavior outputs match.")
    print("Learner solution remained unchanged.")
    print(f"Evidence saved in: {TASK_DIR}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"R09-T004 CHECK FAILED: {error}", file=sys.stderr)
        sys.exit(1)
