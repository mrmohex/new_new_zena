import json
import math
from referencing import Registry, Resource
from pathlib import Path
from jsonschema import Draft202012Validator,FormatChecker



SCHEMAS_DIR = Path(__file__).resolve().parent / "schemas"


SCHEMAS = {
    path.name.removesuffix(".schema.json"): json.loads(
        path.read_text(encoding="utf-8")
    )
    for path in SCHEMAS_DIR.glob("*.schema.json")
}
SCHEMA_REGISTRY = Registry().with_resources(
    (
        f"urn:aria:{name}:1",
        Resource.from_contents(schema)
    )
    for name, schema in SCHEMAS.items()
)

def validate(data: dict) -> list[str]:

    if not isinstance(data, dict):
        return ["Data must be a JSON object"]

    schema_version = data.get("schema")

    if not isinstance(schema_version, str):
        return ["Missing or invalid 'schema' field"]

    schema_name = schema_version.split("/")[0]

    if schema_name not in SCHEMAS:
        return [f"Unknown schema: {schema_name}"]

    selected_schema = SCHEMAS[schema_name]

    validator = Draft202012Validator(
        selected_schema,
        registry=SCHEMA_REGISTRY,
        format_checker=FormatChecker(formats=["date"])
    )

    errors = sorted(
        validator.iter_errors(data),
        key=lambda error: str(error.path)
    )

    problems = []

    for error in errors:

        location = ".".join(str(part) for part in error.path)

        if not location:
            location = "<root>"

        problems.append(
            f"{location}: {error.message}"
        )

    # Return schema errors before semantic validation.
    # This guarantees that required fields and types are valid.
    if problems:
        return problems

    # Apply cross-field validation after schema validation.
    if schema_name == "kb_entry":
        problems.extend(
            _validate_kb_entry_semantics(data)
        )

    return problems

def calculate_wilson_interval(
    successes: int,
    attempts: int
) -> tuple[float, float]:

    if attempts <= 0:
        raise ValueError("Attempts must be positive")

    if not 0 <= successes <= attempts:
        raise ValueError("Invalid number of successes")

    z = 1.959963984540054

    p = successes / attempts

    denominator = 1 + (z ** 2 / attempts)

    center = (
        p + z ** 2 / (2 * attempts)
    ) / denominator

    margin = (
        z * math.sqrt(
            p * (1 - p) / attempts
            + z ** 2 / (4 * attempts ** 2)
        )
    ) / denominator

    lower = (
        0.0 if successes == 0
        else max(0.0, center - margin)
    )

    upper = (
        1.0 if successes == attempts
        else min(1.0, center + margin)
    )

    return lower, upper


def _validate_kb_entry_semantics(
    data: dict
) -> list[str]:

    if data.get("type") != "primitive":
        return []

    effect = data["effect"]

    successes = effect["successes"]
    attempts = effect["attempts"]

    lower, upper = effect["interval"]

    problems = []

    if attempts < 1:

        problems.append(
            "effect.attempts: must be at least 1"
        )

    if successes > attempts:

        problems.append(
            "effect.successes: cannot exceed effect.attempts"
        )

    if not all(math.isfinite(x) for x in (lower, upper)):

        problems.append(
            "effect.interval: bounds must be finite"
        )

    elif lower > upper:

        problems.append(
            "effect.interval: lower bound cannot exceed upper bound"
        )

    if problems:
        return problems

    estimate = successes / attempts

    if not lower <= estimate <= upper:

        problems.append(
            "effect.interval: success estimate is outside interval"
        )

        return problems

    expected_lower, expected_upper = (
        calculate_wilson_interval(
            successes,
            attempts
        )
    )

    lower_matches = math.isclose(
        lower,
        expected_lower,
        rel_tol=0.0,
        abs_tol=1e-8
    )

    upper_matches = math.isclose(
        upper,
        expected_upper,
        rel_tol=0.0,
        abs_tol=1e-8
    )

    if not (lower_matches and upper_matches):

        problems.append(
            "effect.interval: does not match Wilson 95% interval"
        )

    return problems
