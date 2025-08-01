"""Schema validation for agent-compose specifications."""

import json
from pathlib import Path
from typing import Any, Dict, Optional, Union

import yaml
from jsonschema import Draft7Validator, ValidationError, validators


class AgentComposeValidator:
    """Validates agent-compose YAML files against the JSON schema."""
    
    def __init__(self, schema_path: Optional[Path] = None):
        if schema_path is None:
            schema_path = Path(__file__).parent.parent / "schema" / "agent-compose.schema.json"
        
        with open(schema_path) as f:
            self._schema = json.load(f)
        
        # Create validator with format checking
        validator_cls = validators.create(
            meta_schema=Draft7Validator.META_SCHEMA,
            validators=Draft7Validator.VALIDATORS
        )
        self._validator = validator_cls(self._schema, format_checker=Draft7Validator.FORMAT_CHECKER)
    
    def validate(self, data: Dict[str, Any]) -> None:
        """Validate data against schema, raising ValidationError on failure."""
        self._validator.validate(data)
    
    def is_valid(self, data: Dict[str, Any]) -> bool:
        """Check if data is valid without raising exceptions."""
        return self._validator.is_valid(data)
    
    def iter_errors(self, data: Dict[str, Any]):
        """Iterate over validation errors."""
        return self._validator.iter_errors(data)
    
    def validate_file(self, file_path: Union[str, Path]) -> Dict[str, Any]:
        """Load and validate an agent-compose YAML file."""
        with open(file_path) as f:
            data = yaml.safe_load(f)
        
        self.validate(data)
        return data


def format_validation_error(error: ValidationError) -> str:
    """Format a validation error for user-friendly display."""
    path = ".".join(str(p) for p in error.absolute_path) if error.absolute_path else "root"
    return f"  - {path}: {error.message}"

