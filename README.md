# json-output-validator

A dependency-free Python example that makes model JSON output reliable:

- Matches parsed JSON against a JSON Schema subset.
- Rejects malformed JSON, wrong types, missing required fields, and unexpected fields.
- Retries a model call with the validation errors in a repair prompt.

## Run

```bash
python structured_output.py
python test_structured_output.py
```

`structured_output.py` currently provides importable helpers; it does not make live model API calls. Supply a `model_call` function that accepts a prompt and returns a JSON string.

```python
from structured_output import generate_valid_json

schema = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "age": {"type": "integer"},
    },
    "required": ["name", "age"],
    "additionalProperties": False,
}

def model_call(prompt):
    return '{"name":"Ada","age":36}'

result = generate_valid_json(model_call, schema, "Create a person")
assert result == {"name": "Ada", "age": 36}
```
A small script that validates model JSON output against a schema and provides a repair retry path.
