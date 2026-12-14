import unittest

from structured_output import (
    OutputValidationError,
    generate_valid_json,
    validate_output,
)


PERSON_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "age": {"type": "integer"},
        "tags": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["name", "age"],
    "additionalProperties": False,
}


class StructuredOutputTests(unittest.TestCase):
    def test_accepts_valid_typed_output(self):
        value = {"name": "Ada", "age": 36, "tags": ["math", "code"]}
        self.assertEqual(validate_output(value, PERSON_SCHEMA), [])

    def test_rejects_missing_field_wrong_type_and_extra_field(self):
        value = {"name": "Ada", "age": "36", "extra": True}
        errors = validate_output(value, PERSON_SCHEMA)
        self.assertTrue(any("age" in error and "integer" in error for error in errors))
        self.assertIn("$.extra: unexpected property", errors)

        missing = validate_output({"name": "Ada"}, PERSON_SCHEMA)
        self.assertIn("$.age: is required", missing)

    def test_rejects_malformed_json_then_retries_successfully(self):
        calls = []

        def model_call(prompt):
            calls.append(prompt)
            return '{"name":"Ada","age":36}' if len(calls) == 2 else "not json"

        result = generate_valid_json(model_call, PERSON_SCHEMA, "Create a person")
        self.assertEqual(result, {"name": "Ada", "age": 36})
        self.assertEqual(len(calls), 2)
        self.assertIn("Errors:", calls[1])

    def test_raises_after_retries_are_exhausted(self):
        def model_call(prompt):
            return '{"name":"Ada","age":"old"}'

        with self.assertRaises(OutputValidationError):
            generate_valid_json(model_call, PERSON_SCHEMA, "Create a person", 2)


if __name__ == "__main__":
    unittest.main()
