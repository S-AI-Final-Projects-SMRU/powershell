import json
import re
import runpy
import shutil
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EXERCISE_DIR = ROOT / "exercises" / "practice" / "largest-series-product"
CONFIG_CHECKER = ROOT / "tools" / "course_checks" / "r09-t008.py"
OUTPUT_DIR = ROOT / "work" / "R09-T008"

REQUIRED_CASES = [
    "finds the largest product if span equals length",
    "can find the largest product of 2 with numbers in order",
]


def get_declared_file(config, role):
    paths = config["files"].get(role)

    if not isinstance(paths, list) or len(paths) != 1:
        raise ValueError(f"Expected exactly one file for role '{role}'.")

    return paths[0]


def create_fixture(root, name, missing_role=None, unsafe_path=False):
    exercise = root / name
    metadata = exercise / ".meta"
    metadata.mkdir(parents=True)

    files = {
        "solution": ["Solution.ps1"],
        "test": ["Tests.ps1"],
        "example": ["Example.ps1"],
    }

    if missing_role:
        files[missing_role] = [
            "MissingExample.ps1"
            if missing_role == "example"
            else "MissingTests.ps1"
        ]

    if unsafe_path:
        files["example"] = ["../outside-example.ps1"]

    config = {"files": files}

    (metadata / "config.json").write_text(
        json.dumps(config, indent=2),
        encoding="utf-8",
    )

    (exercise / "Solution.ps1").write_text("# fixture\n", encoding="utf-8")

    if missing_role != "test":
        (exercise / "Tests.ps1").write_text("# fixture\n", encoding="utf-8")

    if missing_role != "example" and not unsafe_path:
        (exercise / "Example.ps1").write_text("# fixture\n", encoding="utf-8")

    return exercise


def run_invalid_fixtures(validate_config):
    fixtures = [
        {
            "name": "missing_example_file",
            "missing_role": "example",
            "unsafe_path": False,
            "expected": "Missing example file: MissingExample.ps1",
        },
        {
            "name": "missing_test_file",
            "missing_role": "test",
            "unsafe_path": False,
            "expected": "Missing test file: MissingTests.ps1",
        },
        {
            "name": "path_outside_exercise",
            "missing_role": None,
            "unsafe_path": True,
            "expected": "Unsafe path under 'example': ../outside-example.ps1",
        },
    ]

    results = []

    with tempfile.TemporaryDirectory(prefix="r09-t008-fixtures-") as temp:
        temp_root = Path(temp)

        for fixture in fixtures:
            exercise = create_fixture(
                temp_root,
                fixture["name"],
                fixture["missing_role"],
                fixture["unsafe_path"],
            )

            actual = validate_config(exercise)
            passed = fixture["expected"] in actual

            item = {
                "fixture": fixture["name"],
                "expected_error": fixture["expected"],
                "actual_errors": actual,
                "status": "passed" if passed else "failed",
            }

            results.append(item)

            print(f"\nFixture: {fixture['name']}")
            print(f"Expected: {fixture['expected']}")
            print(f"Actual:   {actual}")
            print(f"Status:   {item['status'].upper()}")

    return results


def run_reference_tests(config):
    solution = get_declared_file(config, "solution")
    test = get_declared_file(config, "test")
    example = get_declared_file(config, "example")

    print("\nResolved through config.json:")
    print(f"Solution: {solution}")
    print(f"Test:     {test}")
    print(f"Example:  {example}")

    with tempfile.TemporaryDirectory(prefix="r09-t008-") as temp:
        temp_root = Path(temp)
        copied_exercise = temp_root / "largest-series-product"

        shutil.copytree(EXERCISE_DIR, copied_exercise)

        (copied_exercise / solution).write_text(
            (EXERCISE_DIR / example).read_text(encoding="utf-8"),
            encoding="utf-8",
        )

        script = temp_root / "run-pester.ps1"

        exercise_path = str(copied_exercise).replace("'", "''")
        test_path = str(Path(test)).replace("'", "''")

        script.write_text(
            f"Set-Location -LiteralPath '{exercise_path}'\n"
            f"$result = Invoke-Pester -Path '.\\{test_path}' "
            "-PassThru -Output Detailed\n"
            'Write-Output "TOTAL_COUNT=$($result.TotalCount)"\n'
            'Write-Output "FAILED_COUNT=$($result.FailedCount)"\n'
            "if ($result.FailedCount -gt 0 -or $result.TotalCount -eq 0) "
            "{ exit 1 }\n",
            encoding="utf-8",
        )

        process = subprocess.run(
            ["pwsh", "-NoProfile", "-File", str(script)],
            capture_output=True,
            text=True,
        )

        output = process.stdout + "\n" + process.stderr
        print("\nPester output:")
        print(output)

        total_match = re.search(r"TOTAL_COUNT=(\d+)", output)
        failed_match = re.search(r"FAILED_COUNT=(\d+)", output)

        if not total_match or not failed_match:
            raise RuntimeError("Could not read Pester test counts.")

        total = int(total_match.group(1))
        failed = int(failed_match.group(1))

        named_cases = {}

        for case in REQUIRED_CASES:
            pattern = r"\[\+\]\s*" + re.escape(case)
            named_cases[case] = {
                "reported": case in output,
                "passed": bool(re.search(pattern, output)),
            }

        return {
            "process_exit_code": process.returncode,
            "total_tests": total,
            "failed_tests": failed,
            "named_cases": named_cases,
            "output": output,
        }


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    checker = runpy.run_path(str(CONFIG_CHECKER))
    validate_config = checker["validate_config"]

    report = {"task": "R09-T008", "exercise": "largest-series-product"}

    real_errors = validate_config(EXERCISE_DIR)

    report["real_configuration"] = {
        "actual_errors": real_errors,
        "status": "passed" if not real_errors else "failed",
    }

    print("Real configuration:")
    print(real_errors if real_errors else "PASSED")

    fixture_results = run_invalid_fixtures(validate_config)
    report["invalid_metadata_fixtures"] = fixture_results

    fixture_path = OUTPUT_DIR / "invalid-metadata-results.json"
    fixture_path.write_text(
        json.dumps(fixture_results, indent=2) + "\n",
        encoding="utf-8",
    )

    config_path = EXERCISE_DIR / ".meta" / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))

    pester = run_reference_tests(config)
    report["reference_validation"] = pester

    fixtures_passed = all(
        item["status"] == "passed" for item in fixture_results
    )

    named_cases_passed = all(
        item["passed"] for item in pester["named_cases"].values()
    )

    pester_passed = (
        pester["process_exit_code"] == 0
        and pester["total_tests"] > 0
        and pester["failed_tests"] == 0
    )

    overall = (
        not real_errors
        and fixtures_passed
        and named_cases_passed
        and pester_passed
    )

    report["overall_status"] = "passed" if overall else "failed"

    results_path = OUTPUT_DIR / "results.json"
    results_path.write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"\nFixture results saved: {fixture_path}")
    print(f"Complete results saved: {results_path}")

    if not overall:
        raise SystemExit("VALIDATION FAILED. Inspect results.json.")

    print("\nVALIDATION PASSED")
    print(f"Pester: {pester['total_tests']} tests, {pester['failed_tests']} failures.")
    print("All three invalid fixtures were rejected.")
    print("Both required named Pester cases passed.")


if __name__ == "__main__":
    main()
