
import json
import re
import tomllib
from pathlib import Path


def validate_config(exercise_dir):
    """Validate configured exercise files and their paths."""

    exercise_dir = Path(exercise_dir).resolve()
    config_path = exercise_dir / ".meta" / "config.json"

    errors = []

    if not config_path.is_file():
        return [f"Missing configuration file: {config_path}"]

    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as error:
        return [f"Cannot read config.json: {error}"]

    files = config.get("files")

    if not isinstance(files, dict):
        return ["The 'files' field must be a JSON object."]

    for role, paths in files.items():
        if not isinstance(paths, list):
            errors.append(f"'{role}' must contain a list of file paths.")
            continue

        for file_path in paths:
            if not isinstance(file_path, str) or not file_path:
                errors.append(f"Invalid path declared under '{role}'.")
                continue

            relative_path = Path(file_path)

            if relative_path.is_absolute() or ".." in relative_path.parts:
                errors.append(f"Unsafe path under '{role}': {file_path}")
                continue

            resolved_path = (exercise_dir / relative_path).resolve()

            if not resolved_path.is_relative_to(exercise_dir):
                errors.append(
                    f"Path escapes exercise directory: {file_path}"
                )
                continue

            if not resolved_path.is_file():
                errors.append(f"Missing {role} file: {file_path}")

    return errors


def find_metadata_gaps(exercise_dir):
    """Report enabled metadata descriptions absent from Pester tests."""

    exercise_dir = Path(exercise_dir).resolve()

    metadata_path = exercise_dir / ".meta" / "tests.toml"
    test_path = exercise_dir / "LargestSeriesProduct.tests.ps1"

    if not metadata_path.is_file():
        return ["Missing metadata file: .meta/tests.toml"]

    if not test_path.is_file():
        return ["Missing Pester test file: LargestSeriesProduct.tests.ps1"]

    try:
        metadata = tomllib.loads(
            metadata_path.read_text(encoding="utf-8")
        )

        test_content = test_path.read_text(encoding="utf-8")

    except (tomllib.TOMLDecodeError, OSError) as error:
        return [f"Cannot inspect metadata coverage: {error}"]

    pester_descriptions = set(
        re.findall(r'It\s+"([^"]+)"', test_content)
    )

    missing_descriptions = []

    for test_data in metadata.values():
        if test_data.get("include", True) is False:
            continue

        description = test_data.get("description")

        if description and description not in pester_descriptions:
            missing_descriptions.append(description)

    return sorted(set(missing_descriptions))


def main():
    repository_root = Path(__file__).resolve().parents[2]

    exercise_dir = (
        repository_root
        / "exercises"
        / "practice"
        / "largest-series-product"
    )

    errors = validate_config(exercise_dir)

    if errors:
        print("CONFIGURATION CHECK FAILED:")

        for error in errors:
            print(f"- {error}")

        raise SystemExit(1)

    print("CONFIGURATION CHECK PASSED")
    print("All declared files exist inside the exercise directory.")

    metadata_gaps = find_metadata_gaps(exercise_dir)

    if metadata_gaps:
        print("\nMETADATA COVERAGE REVIEW REQUIRED:")

        for description in metadata_gaps:
            print(f"- {description}")

        print(
            "\nThese descriptions are not present in the generated "
            "Pester test file."
        )
        print(
            "Review the discrepancy; do not modify generated files "
            "without confirming the intended specification."
        )
    else:
        print("All enabled metadata descriptions have Pester coverage.")


if __name__ == "__main__":
    main()
