import json
from typing import Any, Callable


class OutputValidationError(ValueError):
    """Raised when model output cannot be repaired into the requested shape."""


def validate_output(value: Any, schema: dict[str, Any]) -> list[str]:
    """Validate a value against a small, useful JSON Schema subset."""
    errors: list[str] = []

    def check(current: Any, current_schema: dict[str, Any], path: str = "$") -> None:
        expected = current_schema.get("type")
        type_checks = {
            "object": isinstance(current, dict),
            "array": isinstance(current, list),
            "string": isinstance(current, str),
            "integer": isinstance(current, int) and not isinstance(current, bool),
            "number": isinstance(current, (int, float)) and not isinstance(current, bool),
            "boolean": isinstance(current, bool),
            "null": current is None,
        }
        if expected is not None and not type_checks.get(expected, False):
            errors.append(f"{path}: expected {expected}")
            return

        if isinstance(expected, str) and expected == "object":
            required = current_schema.get("required", [])
            for key in required:
                if key not in current:
                    errors.append(f"{path}.{key}: is required")

            properties = current_schema.get("properties", {})
            for key, child_schema in properties.items():
                if key in current:
                    check(current[key], child_schema, f"{path}.{key}")

            if current_schema.get("additionalProperties") is False:
                for key in current:
                    if key not in properties:
                        errors.append(f"{path}.{key}: unexpected property")

        if isinstance(expected, str) and expected == "array":
            item_schema = current_schema.get("items")
            if item_schema:
                for index, item in enumerate(current):
                    check(item, item_schema, f"{path}[{index}]")

    check(value, schema)
    return errors


def generate_valid_json(
    model_call: Callable[[str], str],
    schema: dict[str, Any],
    prompt: str,
    max_attempts: int = 3,
) -> Any:
    """Generate JSON, validate it, and retry with an explicit repair prompt."""
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")

    repair_prompt = prompt
    for attempt in range(max_attempts):
        raw_output = model_call(repair_prompt)
        try:
            value = json.loads(raw_output)
        except json.JSONDecodeError as exc:
            errors = [f"invalid JSON: {exc.msg}"]
        else:
            errors = validate_output(value, schema)

        if not errors:
            return value

        repair_prompt = (
            f"{prompt}\n\n"
            "Your previous response was invalid. Return only corrected JSON that "
            "matches this JSON Schema. Do not add markdown or explanation.\n"
            f"Schema: {json.dumps(schema)}\n"
            f"Errors: {json.dumps(errors)}"
        )

    raise OutputValidationError(
        f"Model output remained invalid after {max_attempts} attempts: "
        + "; ".join(errors)
    )
