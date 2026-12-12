
import json
import re
import runpy
import shutil
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

EXERCISE_DIR = (
    ROOT / "exercises" / "practice" / "largest-series-product"
)

CONFIG_CHECKER = ROOT / "tools" / "course_checks" / "r09-t008.py"


def get_declared_file(config, role):
    """Get exactly one file path for a configured role."""
    paths = config["files"].get(role)

    if not isinstance(paths, list) or len(paths) != 1:
        raise ValueError(
            f"Expected exactly one file for role '{role}'."
        )

    return paths[0]


def main():
    # 1. Validate the exercise configuration.
    checker = runpy.run_path(str(CONFIG_CHECKER))
    errors = checker["validate_config"](EXERCISE_DIR)

    if errors:
        for error in errors:
            print(f"CONFIGURATION ERROR: {error}")
        raise SystemExit(1)

    # 2. Read the configuration.
    config_path = EXERCISE_DIR / ".meta" / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))

    solution_path = get_declared_file(config, "solution")
    test_path = get_declared_file(config, "test")
    example_path = get_declared_file(config, "example")

    print("Resolved files from config.json:")
    print(f"Solution: {solution_path}")
    print(f"Test:     {test_path}")
    print(f"Example:  {example_path}")

    # 3. Create a temporary copy of the exercise.
    with tempfile.TemporaryDirectory(prefix="r09-t008-") as temporary:
        temporary_dir = Path(temporary)
        copied_exercise = temporary_dir / "largest-series-product"

        shutil.copytree(EXERCISE_DIR, copied_exercise)

        # 4. Replace the learner solution in the temporary copy.
        copied_solution = copied_exercise / solution_path
        reference_example = EXERCISE_DIR / example_path

        copied_solution.write_text(
            reference_example.read_text(encoding="utf-8"),
            encoding="utf-8"
        )

        # 5. Prepare the PowerShell test runner.
        powershell_script = temporary_dir / "run-pester.ps1"

        exercise_path_for_powershell = str(copied_exercise).replace("'", "''")
        test_path_for_powershell = str(Path(test_path)).replace("'", "''")

        powershell_script.write_text(
            f"Set-Location -LiteralPath '{exercise_path_for_powershell}'\n"
            f"$result = Invoke-Pester -Path '.\\{test_path_for_powershell}' -PassThru\n"
            'Write-Output "TOTAL_COUNT=$($result.TotalCount)"\n'
            'Write-Output "FAILED_COUNT=$($result.FailedCount)"\n'
            "if ($result.FailedCount -gt 0 -or $result.TotalCount -eq 0) {\n"
            "    exit 1\n"
            "}\n",
            encoding="utf-8"
        )

        # 6. Run PowerShell.
        result = subprocess.run(
            ["pwsh", "-NoProfile", "-File", str(powershell_script)],
            capture_output=True,
            text=True
        )

        print("\nPester output:")
        print(result.stdout)

        if result.stderr:
            print("PowerShell errors:")
            print(result.stderr)

        # 7. Check the process exit code.
        if result.returncode != 0:
            raise SystemExit(
                f"Pester process failed with exit code {result.returncode}."
            )

        # 8. Validate the test counts.
        total_match = re.search(r"TOTAL_COUNT=(\d+)", result.stdout)
        failed_match = re.search(r"FAILED_COUNT=(\d+)", result.stdout)

        if not total_match or not failed_match:
            raise SystemExit("Could not read Pester test counts.")

        total_count = int(total_match.group(1))
        failed_count = int(failed_match.group(1))

        if total_count == 0:
            raise SystemExit("Pester executed zero tests.")

        if failed_count > 0:
            raise SystemExit(f"{failed_count} Pester test(s) failed.")

        print(
            f"VALIDATION PASSED: {total_count} tests, "
            f"{failed_count} failures."
        )


if __name__ == "__main__":
    main()
