import argparse
import json
import sys

from pathlib import Path

from .validate import validate


BASE_DIR = Path(__file__).resolve().parent

EXPECTED_SCHEMAS = frozenset({
    "attempt",
    "correction",
    "evidence",
    "kb_entry",
    "note",
    "oracle_result",
    "pair",
    "strategy",
})

def check_file(path: Path, should_be_valid: bool = True) -> bool:

    try:
        data = json.loads(path.read_text(encoding="utf-8"))

    except (OSError, json.JSONDecodeError) as error:
        print(f"[FAIL] {path}: {error}")
        return False

    problems = validate(data)

    is_valid = len(problems) == 0

    passed = is_valid == should_be_valid

    status = "PASS" if passed else "FAIL"

    print(f"[{status}] {path.name}")

    if not passed:

        for problem in problems:
            print(f"  - {problem}")

        if not problems:
            print("  - Invalid example unexpectedly passed validation")

    return passed


def validate_all() -> bool:

    schemas_dir = BASE_DIR / "schemas"

    schema_names = {
        path.name.removesuffix(".schema.json")
        for path in schemas_dir.glob("*.schema.json")
    }

    if not schema_names:
        print("[FAIL] No schemas found")
        return False
    missing_schemas = EXPECTED_SCHEMAS - schema_names

    unexpected_schemas = schema_names - EXPECTED_SCHEMAS

    if missing_schemas or unexpected_schemas:

        if missing_schemas:
            print(
                "[FAIL] Missing required schemas: "
                + ", ".join(sorted(missing_schemas))
            )

        if unexpected_schemas:
            print(
                "[FAIL] Unexpected schemas: "
                + ", ".join(sorted(unexpected_schemas))
            )

        covered = len(schema_names & EXPECTED_SCHEMAS)

        print(
            f"Schemas covered: "
            f"{covered}/{len(EXPECTED_SCHEMAS)}"
        )

        return False

    results = []

    for name in sorted(schema_names):

        valid_path = BASE_DIR / "examples" / f"{name}.json"

        invalid_path = BASE_DIR / "examples_invalid" / f"{name}.json"

        results.append(
            check_file(valid_path, should_be_valid=True)
        )

        results.append(
            check_file(invalid_path, should_be_valid=False)
        )

    passed_count = sum(results)

    print(f"\nResults: {passed_count}/{len(results)} tests passed")

    print(
        f"Schemas covered: "
        f"{len(schema_names & EXPECTED_SCHEMAS)}/{len(EXPECTED_SCHEMAS)}"
    )

    return all(results)


def main() -> int:

    parser = argparse.ArgumentParser(
        description="ARIA Contracts Validator"
    )

    parser.add_argument("command", choices=["validate"])

    parser.add_argument("file", nargs="?")

    parser.add_argument("--all", action="store_true")

    args = parser.parse_args()

    if args.all:

        if args.file:
            parser.error("Use a file OR --all, not both")

        success = validate_all()

    elif args.file:

        success = check_file(
            Path(args.file),
            should_be_valid=True
        )

    else:
        parser.error("Provide a file or --all")

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())