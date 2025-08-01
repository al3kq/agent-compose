"""Tests for agent-compose schema validation."""

import json
import pytest
from jsonschema import ValidationError

from cli.validate import AgentComposeValidator, format_validation_error


class TestAgentComposeValidator:
    """Test the AgentComposeValidator class."""
    
    def test_validate_simple_spec(self, sample_agent_spec):
        """Test validation of a simple valid specification."""
        validator = AgentComposeValidator()
        # Should not raise any exceptions
        validator.validate(sample_agent_spec)
        assert validator.is_valid(sample_agent_spec)
    
    def test_validate_complex_spec(self, complex_agent_spec):
        """Test validation of a complex specification with all features."""
        validator = AgentComposeValidator()
        validator.validate(complex_agent_spec)
        assert validator.is_valid(complex_agent_spec)
    
    def test_invalid_spec_raises_error(self, invalid_agent_spec):
        """Test that invalid specifications raise ValidationError."""
        validator = AgentComposeValidator()
        
        with pytest.raises(ValidationError):
            validator.validate(invalid_agent_spec)
        
        assert not validator.is_valid(invalid_agent_spec)
    
    def test_validate_file(self, agent_spec_file):
        """Test validation of a file."""
        validator = AgentComposeValidator()
        result = validator.validate_file(agent_spec_file)
        
        assert result is not None
        assert "version" in result
        assert "agents" in result
    
    def test_missing_required_fields(self):
        """Test validation with missing required fields."""
        validator = AgentComposeValidator()
        
        # Missing version
        spec = {"agents": {"test": {"runtime": "generic", "model": "gpt-4", "goal": "test"}}}
        with pytest.raises(ValidationError) as exc_info:
            validator.validate(spec)
        assert "version" in str(exc_info.value)
        
        # Missing agents
        spec = {"version": "0.1"}
        with pytest.raises(ValidationError) as exc_info:
            validator.validate(spec)
        assert "agents" in str(exc_info.value)
    
    def test_invalid_runtime(self):
        """Test validation with invalid runtime."""
        validator = AgentComposeValidator()
        
        spec = {
            "version": "0.1",
            "agents": {
                "test": {
                    "runtime": "invalid_runtime",
                    "model": "gpt-4",
                    "goal": "test"
                }
            }
        }
        
        with pytest.raises(ValidationError) as exc_info:
            validator.validate(spec)
        assert "invalid_runtime" in str(exc_info.value)
    
    def test_invalid_version_format(self):
        """Test validation with invalid version format."""
        validator = AgentComposeValidator()
        
        spec = {
            "version": "invalid",
            "agents": {
                "test": {"runtime": "generic", "model": "gpt-4", "goal": "test"}
            }
        }
        
        with pytest.raises(ValidationError):
            validator.validate(spec)
    
    def test_invalid_restart_policy(self):
        """Test validation with invalid restart policy."""
        validator = AgentComposeValidator()
        
        spec = {
            "version": "0.1",
            "agents": {
                "test": {
                    "runtime": "generic",
                    "model": "gpt-4",
                    "goal": "test",
                    "restart": "invalid_policy"
                }
            }
        }
        
        with pytest.raises(ValidationError):
            validator.validate(spec)
    
    def test_invalid_resource_format(self):
        """Test validation with invalid resource format."""
        validator = AgentComposeValidator()
        
        spec = {
            "version": "0.1",
            "agents": {
                "test": {
                    "runtime": "generic",
                    "model": "gpt-4",
                    "goal": "test",
                    "resources": {
                        "cpus": "invalid",  # Should be numeric
                        "memory": "invalid"  # Should match pattern
                    }
                }
            }
        }
        
        with pytest.raises(ValidationError):
            validator.validate(spec)
    
    def test_permissions_validation(self):
        """Test validation of permissions field."""
        validator = AgentComposeValidator()
        
        # Valid permissions
        spec = {
            "version": "0.1",
            "agents": {
                "test": {
                    "runtime": "generic",
                    "model": "gpt-4",
                    "goal": "test",
                    "permissions": {
                        "tools": ["web_search"],
                        "egress_allow": ["api.openai.com"],
                        "max_tokens_per_min": 1000,
                        "max_usd_per_hour": 5.0
                    }
                }
            }
        }
        validator.validate(spec)
        
        # Invalid permissions - negative values
        spec["agents"]["test"]["permissions"]["max_tokens_per_min"] = -1
        with pytest.raises(ValidationError):
            validator.validate(spec)
    
    def test_healthcheck_validation(self):
        """Test validation of healthcheck configuration."""
        validator = AgentComposeValidator()
        
        # Valid healthcheck
        spec = {
            "version": "0.1",
            "agents": {
                "test": {
                    "runtime": "generic",
                    "model": "gpt-4",
                    "goal": "test",
                    "healthcheck": {
                        "interval": "30s",
                        "timeout": "10s"
                    }
                }
            }
        }
        validator.validate(spec)
        
        # Invalid time format
        spec["agents"]["test"]["healthcheck"]["interval"] = "invalid"
        with pytest.raises(ValidationError):
            validator.validate(spec)


class TestValidationErrorFormatting:
    """Test validation error formatting."""
    
    def test_format_validation_error(self):
        """Test formatting of validation errors."""
        validator = AgentComposeValidator()
        
        invalid_spec = {
            "version": "0.1",
            "agents": {
                "test": {
                    "runtime": "invalid_runtime",
                    "model": "gpt-4"
                    # Missing goal
                }
            }
        }
        
        errors = list(validator.iter_errors(invalid_spec))
        assert len(errors) > 0
        
        for error in errors:
            formatted = format_validation_error(error)
            assert isinstance(formatted, str)
            assert ":" in formatted  # Should have path: message format
    
    def test_nested_validation_error_path(self):
        """Test that nested validation errors show correct paths."""
        validator = AgentComposeValidator()
        
        invalid_spec = {
            "version": "0.1",
            "agents": {
                "test": {
                    "runtime": "generic",
                    "model": "gpt-4",
                    "goal": "test",
                    "permissions": {
                        "max_tokens_per_min": "not_a_number"
                    }
                }
            }
        }
        
        errors = list(validator.iter_errors(invalid_spec))
        error_messages = [format_validation_error(e) for e in errors]
        
        # Should include the path to the nested field
        assert any("permissions" in msg for msg in error_messages)