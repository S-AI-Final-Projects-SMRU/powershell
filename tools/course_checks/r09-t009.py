import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

DEFAULT_EXERCISE_DIR = (
    ROOT / "exercises" / "practice" / "grains"
)


def get_configured_file(config, role, exercise_dir):
    """Resolve and validate one file declared in config.json."""

    files = config.get("files", {})
    paths = files.get(role)

    if not isinstance(paths, list) or len(paths) != 1:
        raise ValueError(
            f"Expected exactly one configured file for '{role}'."
        )

    if not isinstance(paths[0], str) or not paths[0].strip():
        raise ValueError(
            f"Invalid file path configured for '{role}'."
        )

    relative_path = Path(paths[0])

    if relative_path.is_absolute() or ".." in relative_path.parts:
        raise ValueError(
            f"Unsafe path configured for '{role}': {relative_path}"
        )

    exercise_root = exercise_dir.resolve()
    full_path = (exercise_root / relative_path).resolve()

    if not full_path.is_relative_to(exercise_root):
        raise ValueError(
            f"Configured path escapes the exercise directory: "
            f"{relative_path}"
        )

    if not full_path.is_file():
        raise FileNotFoundError(
            f"Configured {role} file does not exist: {relative_path}"
        )

    return relative_path


def load_exercise_config(exercise_dir):
    """Load config.json and resolve the required exercise files."""

    config_path = exercise_dir / ".meta" / "config.json"

    if not config_path.is_file():
        raise FileNotFoundError(
            f"Configuration file not found: {config_path}"
        )

    config = json.loads(config_path.read_text(encoding="utf-8"))

    solution_path = get_configured_file(
        config, "solution", exercise_dir
    )
    test_path = get_configured_file(
        config, "test", exercise_dir
    )
    example_path = get_configured_file(
        config, "example", exercise_dir
    )

    return solution_path, test_path, example_path


def calculate_hash(file_path):
    """Calculate a SHA-256 hash without loading the whole file."""

    digest = hashlib.sha256()

    with file_path.open("rb") as file:
        for chunk in iter(lambda: file.read(8192), b""):
            digest.update(chunk)

    return digest.hexdigest()


def create_pester_script(exercise_copy, test_path):
    """Create the PowerShell script that runs Pester."""

    script_path = exercise_copy.parent / "run-pester.ps1"

    exercise_path = str(exercise_copy).replace("'", "''")
    test_path_text = str(test_path).replace("'", "''")

    script = f"""
$ErrorActionPreference = 'Stop'

Set-Location -LiteralPath '{exercise_path}'

$result = Invoke-Pester -Path '.\\{test_path_text}' -PassThru

if ($null -eq $result) {{
    Write-Error 'Pester did not return a test result.'
    exit 1
}}

Write-Output "TOTAL_COUNT=$($result.TotalCount)"
Write-Output "FAILED_COUNT=$($result.FailedCount)"

if ($result.TotalCount -eq 0 -or $result.FailedCount -gt 0) {{
    exit 1
}}
"""

    script_path.write_text(script, encoding="utf-8")

    return script_path


def run_isolated(exercise_dir):
    """Run Grains tests against the reference in a temporary copy."""

    exercise_dir = exercise_dir.resolve()

    solution_path, test_path, example_path = load_exercise_config(
        exercise_dir
    )

    original_solution = exercise_dir / solution_path
    original_hash = calculate_hash(original_solution)

    print("Resolved files from config.json:")
    print(f"Solution: {solution_path}")
    print(f"Test:     {test_path}")
    print(f"Example:  {example_path}")

    temporary_path = None

    try:
        with tempfile.TemporaryDirectory(
            prefix="r09-t009-"
        ) as temporary:

            temporary_path = Path(temporary)
            exercise_copy = temporary_path / "grains"

            # Copy the entire exercise, including hidden files.
            shutil.copytree(exercise_dir, exercise_copy)

            copied_solution = exercise_copy / solution_path
            copied_example = exercise_copy / example_path

            # Replace only the solution in the temporary copy.
            shutil.copy2(copied_example, copied_solution)

            print("\nRunning Pester against the reference solution...")

            pester_script = create_pester_script(
                exercise_copy, test_path
            )

            result = subprocess.run(
                [
                    "pwsh",
                    "-NoProfile",
                    "-NonInteractive",
                    "-File",
                    str(pester_script),
                ],
                capture_output=True,
                text=True,
                check=False,
            )

            if result.stdout:
                print("\nPester output:")
                print(result.stdout)

            if result.stderr:
                print("\nPowerShell errors:")
                print(result.stderr)

            total_match = re.search(
                r"TOTAL_COUNT=(\d+)", result.stdout
            )
            failed_match = re.search(
                r"FAILED_COUNT=(\d+)", result.stdout
            )

            if not total_match or not failed_match:
                raise RuntimeError(
                    "Could not read the Pester test counts."
                )

            total_count = int(total_match.group(1))
            failed_count = int(failed_match.group(1))

            print(f"\nActual tests executed: {total_count}")
            print(f"Failed tests: {failed_count}")
            print(f"PowerShell exit code: {result.returncode}")

            # Check test counts before checking the process exit code.
            if total_count == 0:
                raise RuntimeError(
                    "Pester executed zero tests."
                )

            if failed_count > 0:
                raise RuntimeError(
                    f"{failed_count} Pester test(s) failed."
                )

            if result.returncode != 0:
                raise RuntimeError(
                    f"Pester process failed with exit code "
                    f"{result.returncode}."
                )

            print("\nPester validation passed.")

    finally:
        # Confirm that the original learner solution was not changed.
        final_hash = calculate_hash(original_solution)

        if final_hash != original_hash:
            raise RuntimeError(
                "The original learner solution changed during testing!"
            )

        print("\nLearner solution hash unchanged.")

    if temporary_path is not None and temporary_path.exists():
        raise RuntimeError(
            "Temporary directory was not cleaned up."
        )

    print("Temporary directory cleanup verified.")
    print("\nVALIDATION PASSED.")


def main():
    parser = argparse.ArgumentParser(
        description="Run isolated Pester tests for the Grains exercise."
    )

    parser.add_argument(
        "--exercise-dir",
        type=Path,
        default=DEFAULT_EXERCISE_DIR,
        help="Exercise directory (defaults to the repository Grains exercise).",
    )

    args = parser.parse_args()

    try:
        run_isolated(args.exercise_dir)
        return 0

    except (
        OSError,
        ValueError,
        RuntimeError,
        json.JSONDecodeError,
    ) as error:
        print(f"\nVALIDATION FAILED: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
