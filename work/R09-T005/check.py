
from __future__ import annotations

import hashlib
import json
import math
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

EXERCISE_REL = Path("exercises/practice/rectangles")
EVIDENCE_DIR = ROOT / "work" / "R09-T005"

REPETITIONS = 5
EXPECTED_TEST_COUNT = 14

BENCHMARK_SIZES = [
    (2, 2),
    (4, 4),
    (6, 6),
]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def run_command(command: list[str], cwd: Path | None = None):
    result = subprocess.run(
        command,
        cwd=cwd,
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Command failed with exit code {result.returncode}:\n"
            f"{' '.join(command)}\n"
            f"STDOUT:\n{result.stdout}\n"
            f"STDERR:\n{result.stderr}"
        )

    return result


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for block in iter(lambda: file.read(65536), b""):
            digest.update(block)

    return digest.hexdigest()


def build_grid(cell_rows: int, cell_columns: int) -> list[str]:
    rows = []

    for row in range(2 * cell_rows + 1):
        characters = []

        for column in range(2 * cell_columns + 1):
            if row % 2 == 0 and column % 2 == 0:
                character = "+"
            elif row % 2 == 0:
                character = "-"
            elif column % 2 == 0:
                character = "|"
            else:
                character = " "

            characters.append(character)

        rows.append("".join(characters))

    return rows


def expected_rectangles(
    cell_rows: int,
    cell_columns: int,
) -> int:
    horizontal_pairs = cell_rows * (cell_rows + 1) // 2
    vertical_pairs = cell_columns * (cell_columns + 1) // 2

    return horizontal_pairs * vertical_pairs


def create_benchmark_inputs() -> dict:
    cases = []

    for cell_rows, cell_columns in BENCHMARK_SIZES:
        strings = build_grid(cell_rows, cell_columns)

        cases.append(
            {
                "name": f"{cell_rows}x{cell_columns} cell grid",
                "cell_rows": cell_rows,
                "cell_columns": cell_columns,
                "character_rows": len(strings),
                "character_columns": len(strings[0]),
                "strings": strings,
                "expected_rectangles": expected_rectangles(
                    cell_rows,
                    cell_columns,
                ),
            }
        )

    return {
        "input_size_definition": (
            "Input size is measured in rectangular cells. "
            "A grid with r cell rows and c cell columns contains "
            "2r+1 character rows and 2c+1 characters per row."
        ),
        "repetitions": REPETITIONS,
        "cases": cases,
    }


POWERSHELL_RUNNER = r"""
param(
    [string]$ExercisePath,
    [string]$TestPath,
    [string]$SolutionPath,
    [string]$InputsPath,
    [string]$ResultsPath
)

$ErrorActionPreference = "Stop"

try {
    Set-Location -LiteralPath $ExercisePath

    $testResult = Invoke-Pester -Path $TestPath -PassThru

    if ($null -eq $testResult) {
        throw "Pester did not return a test result."
    }

    $totalCount = [int]$testResult.TotalCount
    $passedCount = [int]$testResult.PassedCount
    $failedCount = [int]$testResult.FailedCount

    if ($totalCount -eq 0) {
        throw "Pester executed zero tests."
    }

    if ($failedCount -gt 0) {
        throw "Pester reported $failedCount failed tests."
    }

    if ($totalCount -ne 14) {
        throw "Expected 14 tests, but Pester executed $totalCount."
    }

    . (Join-Path $ExercisePath $SolutionPath)

    $inputs = Get-Content -LiteralPath $InputsPath -Raw |
        ConvertFrom-Json

    $benchmarkResults = @()

    foreach ($case in $inputs.cases) {
        [string[]]$diagram = @($case.strings)

        $actual = Get-Rectangles -Strings $diagram

        if ([int]$actual -ne [int]$case.expected_rectangles) {
            throw (
                "Correctness failure for {0}: expected {1}, got {2}." -f
                $case.name,
                $case.expected_rectangles,
                $actual
            )
        }

        $null = Get-Rectangles -Strings $diagram

        $times = [System.Collections.Generic.List[double]]::new()

        for ($repetition = 1; $repetition -le [int]$inputs.repetitions; $repetition++) {
            $stopwatch = [System.Diagnostics.Stopwatch]::StartNew()

            $measuredResult = Get-Rectangles -Strings $diagram

            $stopwatch.Stop()

            if ([int]$measuredResult -ne [int]$case.expected_rectangles) {
                throw "Correctness failure during timing for $($case.name)."
            }

            $times.Add($stopwatch.Elapsed.TotalMilliseconds)
        }

        $sortedTimes = @($times.ToArray() | Sort-Object)

        $middle = [int][Math]::Floor($sortedTimes.Count / 2)

        if ($sortedTimes.Count % 2 -eq 1) {
            $median = [double]$sortedTimes[$middle]
        }
        else {
            $median = (
                [double]$sortedTimes[$middle - 1] +
                [double]$sortedTimes[$middle]
            ) / 2
        }

        $benchmarkResults += [pscustomobject]@{
            name = $case.name
            cell_rows = $case.cell_rows
            cell_columns = $case.cell_columns
            character_rows = $case.character_rows
            character_columns = $case.character_columns
            expected = [int]$case.expected_rectangles
            actual = [int]$actual
            repetitions = $times.Count
            timings_ms = @($times.ToArray())
            median_ms = $median
        }
    }

    $finalResult = [ordered]@{
        pester = [ordered]@{
            total_count = $totalCount
            passed_count = $passedCount
            failed_count = $failedCount
        }
        benchmarks = @($benchmarkResults)
    }

    $finalResult |
        ConvertTo-Json -Depth 8 |
        Set-Content -LiteralPath $ResultsPath -Encoding utf8

    exit 0
}
catch {
    [Console]::Error.WriteLine($_.ToString())
    exit 1
}
"""


def main() -> None:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

    exercise_source = ROOT / EXERCISE_REL
    config_path = exercise_source / ".meta" / "config.json"

    require(exercise_source.is_dir(), "Exercise directory is missing.")
    require(config_path.is_file(), "Exercise config.json is missing.")

    config = json.loads(config_path.read_text(encoding="utf-8"))

    solution_files = config["files"]["solution"]
    test_files = config["files"]["test"]
    example_files = config["files"]["example"]

    require(len(solution_files) == 1, "Expected one solution file.")
    require(len(test_files) == 1, "Expected one test file.")
    require(len(example_files) == 1, "Expected one example file.")

    solution_rel = Path(solution_files[0])
    test_rel = Path(test_files[0])
    example_rel = Path(example_files[0])

    learner_solution = exercise_source / solution_rel
    test_source = exercise_source / test_rel
    reference_source = exercise_source / example_rel

    for path in (learner_solution, test_source, reference_source):
        require(path.is_file(), f"Required file is missing: {path}")

    learner_hash_before = sha256_file(learner_solution)

    pwsh = shutil.which("pwsh")
    require(pwsh is not None, "PowerShell 7 (pwsh) was not found.")

    powershell_version = run_command([pwsh, "--version"]).stdout.strip()

    pester_command = (
        "$module = Get-Module -ListAvailable Pester "
        "| Sort-Object Version -Descending "
        "| Select-Object -First 1; "
        "if ($null -eq $module) { exit 1 }; "
        "$module.Version.ToString()"
    )

    pester_version = run_command(
        [pwsh, "-NoProfile", "-Command", pester_command]
    ).stdout.strip()

    require(bool(pester_version), "Pester is not installed.")

    tool_versions = (
        f"Python: {sys.version.split()[0]}\n"
        f"Platform: {platform.platform()}\n"
        f"PowerShell: {powershell_version}\n"
        f"Pester: {pester_version}\n"
    )

    (EVIDENCE_DIR / "tool-versions.txt").write_text(
        tool_versions,
        encoding="utf-8",
    )

    benchmark_inputs = create_benchmark_inputs()

    inputs_path = EVIDENCE_DIR / "inputs.json"

    inputs_path.write_text(
        json.dumps(benchmark_inputs, indent=2) + "\n",
        encoding="utf-8",
    )

    results_path = EVIDENCE_DIR / "results.json"

    with tempfile.TemporaryDirectory(
        prefix="rectangles-reference-"
    ) as temporary_directory:

        temporary_root = Path(temporary_directory)
        temporary_exercise = temporary_root / "rectangles"

        shutil.copytree(exercise_source, temporary_exercise)

        require(
            (temporary_exercise / ".meta" / "config.json").is_file(),
            "Hidden .meta files were not copied.",
        )

        temporary_solution = temporary_exercise / solution_rel

        shutil.copy2(reference_source, temporary_solution)

        runner_path = temporary_root / "run_reference.ps1"

        runner_path.write_text(
            POWERSHELL_RUNNER,
            encoding="utf-8",
        )

        command = [
            pwsh,
            "-NoProfile",
            "-File",
            str(runner_path),
            "-ExercisePath",
            str(temporary_exercise),
            "-TestPath",
            test_rel.as_posix(),
            "-SolutionPath",
            solution_rel.as_posix(),
            "-InputsPath",
            str(inputs_path),
            "-ResultsPath",
            str(results_path),
        ]

        child = subprocess.run(
            command,
            capture_output=True,
            text=True,
        )

        if child.returncode != 0:
            raise RuntimeError(
                f"PowerShell exited with code {child.returncode}.\n"
                f"STDOUT:\n{child.stdout}\n"
                f"STDERR:\n{child.stderr}"
            )

    require(results_path.is_file(), "PowerShell did not create results.json.")

    results = json.loads(results_path.read_text(encoding="utf-8"))

    pester = results["pester"]

    require(
        pester["total_count"] > 0,
        "Pester executed zero tests.",
    )

    require(
        pester["failed_count"] == 0,
        "One or more Pester tests failed.",
    )

    require(
        pester["total_count"] == EXPECTED_TEST_COUNT,
        "The number of executed tests was not 14.",
    )

    for case in results["benchmarks"]:
        require(
            case["actual"] == case["expected"],
            f"Incorrect benchmark result: {case['name']}",
        )

        require(
            case["repetitions"] >= 5,
            f"Insufficient repetitions: {case['name']}",
        )

        require(
            len(case["timings_ms"]) >= 5,
            f"Missing timing measurements: {case['name']}",
        )

        calculated_median = statistics.median(case["timings_ms"])

        require(
            math.isclose(
                calculated_median,
                case["median_ms"],
                rel_tol=1e-9,
                abs_tol=1e-9,
            ),
            f"Median verification failed: {case['name']}",
        )

    learner_hash_after = sha256_file(learner_solution)

    require(
        learner_hash_before == learner_hash_after,
        "The learner solution was modified.",
    )

    results["measurement_scope"] = (
        "Timing covers Get-Rectangles calls inside an already-running "
        "PowerShell process. PowerShell process startup, Python startup, "
        "temporary copying, Pester execution, input generation and file "
        "I/O are excluded. PowerShell compilation time is not applicable."
    )

    results_path.write_text(
        json.dumps(results, indent=2) + "\n",
        encoding="utf-8",
    )

    print(
        f"Pester: {pester['passed_count']}/{pester['total_count']} passed; "
        f"{pester['failed_count']} failed."
    )

    for case in results["benchmarks"]:
        print(
            f"{case['name']}: expected={case['expected']}, "
            f"actual={case['actual']}, "
            f"median={case['median_ms']:.6f} ms"
        )

    print("Learner solution unchanged.")
    print("All checks passed.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
