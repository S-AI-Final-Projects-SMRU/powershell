import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

EXERCISE_DIR = ROOT / "exercises" / "practice" / "grains"
RUNNER = ROOT / "tools" / "course_checks" / "r09-t009.py"


def calculate_hash(file_path):
    """Calculate the SHA-256 hash of a file."""

    digest = hashlib.sha256()

    with file_path.open("rb") as file:
        for chunk in iter(lambda: file.read(8192), b""):
            digest.update(chunk)

    return digest.hexdigest()


def get_configured_path(config, role):
    """Read one file path from the exercise configuration."""

    paths = config.get("files", {}).get(role)

    if not isinstance(paths, list) or len(paths) != 1:
        raise ValueError(
            f"Expected exactly one configured file for '{role}'."
        )

    return Path(paths[0])


def require(condition, message):
    """Stop the checker when an expected condition is not met."""

    if not condition:
        raise RuntimeError(message)


def get_count(output, label):
    """Extract a test count from the runner's output."""

    match = re.search(rf"{label}=(\d+)", output)

    if not match:
        raise RuntimeError(
            f"Could not find {label} in runner output."
        )

    return int(match.group(1))


def get_runner_temporary_directories():
    """List existing temporary directories created by the runner."""

    temporary_root = Path(tempfile.gettempdir())

    return {
        path.resolve()
        for path in temporary_root.glob("r09-t009-*")
    }


def run_scenario(name, exercise_copy, original_hash):
    """Run the actual runner against one prepared exercise copy."""

    solution_path = get_configured_path(
        json.loads(
            (exercise_copy / ".meta" / "config.json").read_text(
                encoding="utf-8"
            )
        ),
        "solution",
    )

    copied_solution = exercise_copy / solution_path
    fixture_hash_before = calculate_hash(copied_solution)

    original_hash_before = calculate_hash(
        EXERCISE_DIR / solution_path
    )

    temporary_directories_before = (
        get_runner_temporary_directories()
    )

    print(f"\n--- {name} ---")

    result = subprocess.run(
        [
            sys.executable,
            str(RUNNER),
            "--exercise-dir",
            str(exercise_copy),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )

    print(result.stdout)

    if result.stderr:
        print("Runner errors:")
        print(result.stderr)

    fixture_hash_after = calculate_hash(copied_solution)

    original_hash_after = calculate_hash(
        EXERCISE_DIR / solution_path
    )

    temporary_directories_after = (
        get_runner_temporary_directories()
    )

    # Check that neither learner solution was modified.
    require(
        fixture_hash_before == fixture_hash_after,
        f"{name}: fixture learner solution was modified.",
    )

    require(
        original_hash_before == original_hash_after == original_hash,
        f"{name}: original learner solution was modified.",
    )

    # Check that the runner removed its temporary directory.
    new_temporary_directories = (
        temporary_directories_after
        - temporary_directories_before
    )

    require(
        not new_temporary_directories,
        f"{name}: runner temporary directories were not cleaned up: "
        f"{new_temporary_directories}",
    )

    print("Learner solution hashes unchanged.")
    print("Runner temporary directory cleanup verified.")

    return result


def main():
    """Test success, failure, and zero-test behavior."""

    require(EXERCISE_DIR.is_dir(), "Grains exercise not found.")
    require(RUNNER.is_file(), "R09-T009 runner not found.")

    config_path = EXERCISE_DIR / ".meta" / "config.json"

    config = json.loads(
        config_path.read_text(encoding="utf-8")
    )

    solution_path = get_configured_path(config, "solution")
    test_path = get_configured_path(config, "test")
    example_path = get_configured_path(config, "example")

    original_solution = EXERCISE_DIR / solution_path
    original_hash = calculate_hash(original_solution)

    print("R09-T009 automated checker")
    print(f"Exercise: {EXERCISE_DIR}")
    print(f"Runner:   {RUNNER}")

    with tempfile.TemporaryDirectory(
        prefix="r09-t009-check-"
    ) as temporary:

        temporary_root = Path(temporary)

        # Scenario 1: The real reference solution should pass.
        success_copy = temporary_root / "success"

        shutil.copytree(EXERCISE_DIR, success_copy)

        success_result = run_scenario(
            "SCENARIO 1: SUCCESS",
            success_copy,
            original_hash,
        )

        require(
            success_result.returncode == 0,
            "Success scenario should return exit code 0.",
        )

        success_output = success_result.stdout

        require(
            get_count(success_output, "TOTAL_COUNT") == 11,
            "Success scenario should execute all 11 Grains tests.",
        )

        require(
            get_count(success_output, "FAILED_COUNT") == 0,
            "Success scenario should have zero failed tests.",
        )

        print("SUCCESS SCENARIO PASSED.")

        # Scenario 2: An incorrect reference should fail.
        failure_copy = temporary_root / "failure"

        shutil.copytree(EXERCISE_DIR, failure_copy)

        wrong_reference = """
function Get-GrainSquare {
    param([int]$Number)
    return 0
}

function Get-GrainTotal {
    return 0
}
"""

        (failure_copy / example_path).write_text(
            wrong_reference,
            encoding="utf-8",
        )

        failure_result = run_scenario(
            "SCENARIO 2: DELIBERATE FAILURE",
            failure_copy,
            original_hash,
        )

        require(
            failure_result.returncode != 0,
            "Failure scenario should return a non-zero exit code.",
        )

        failure_output = failure_result.stdout

        require(
            get_count(failure_output, "TOTAL_COUNT") > 0,
            "Failure scenario should execute tests.",
        )

        require(
            get_count(failure_output, "FAILED_COUNT") > 0,
            "Incorrect reference should cause test failures.",
        )

        print("FAILURE SCENARIO PASSED.")

        # Scenario 3: An empty test file must be rejected.
        empty_copy = temporary_root / "empty"

        shutil.copytree(EXERCISE_DIR, empty_copy)

        (empty_copy / test_path).write_text(
            "# Deliberately empty test selection.\n",
            encoding="utf-8",
        )

        empty_result = run_scenario(
            "SCENARIO 3: ZERO TESTS",
            empty_copy,
            original_hash,
        )

        require(
            empty_result.returncode != 0,
            "Zero-test scenario should return a non-zero exit code.",
        )

        empty_output = empty_result.stdout

        require(
            get_count(empty_output, "TOTAL_COUNT") == 0,
            "Empty test scenario should execute zero tests.",
        )

        require(
            "zero tests" in empty_output.lower(),
            "Runner should clearly report the zero-test condition.",
        )

        print("ZERO-TEST SCENARIO PASSED.")

    # Final check of the real learner solution.
    final_hash = calculate_hash(original_solution)

    require(
        final_hash == original_hash,
        "Original learner solution changed during automated checks.",
    )

    print("\n" + "=" * 50)
    print("ALL THREE SCENARIOS PASSED.")
    print("Original learner solution remains unchanged.")
    print("Automated checker completed successfully.")
    print("=" * 50)


if __name__ == "__main__":
    try:
        main()
    except (
        OSError,
        ValueError,
        RuntimeError,
        subprocess.TimeoutExpired,
        json.JSONDecodeError,
    ) as error:
        print(f"\nCHECK FAILED: {error}")
        raise SystemExit(1)
