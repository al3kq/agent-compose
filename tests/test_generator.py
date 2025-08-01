"""Tests for agent-compose generator pipeline."""

import io
import yaml
from pathlib import Path

import pytest
from jsonschema import ValidationError

from cli.generator import AgentComposeGenerator


class TestAgentComposeGenerator:
    """Test the AgentComposeGenerator class."""
    
    def test_load_spec_valid_file(self, agent_spec_file):
        """Test loading a valid specification file."""
        generator = AgentComposeGenerator()
        spec = generator.load_spec(agent_spec_file)
        
        assert spec is not None
        assert "version" in spec
        assert "agents" in spec
        assert spec["version"] == "0.1"
    
    def test_load_spec_invalid_file(self, temp_dir):
        """Test loading an invalid specification file."""
        invalid_file = temp_dir / "invalid.yml"
        with open(invalid_file, 'w') as f:
            yaml.dump({"version": "0.1", "agents": {}}, f)  # Empty agents (invalid)
        
        generator = AgentComposeGenerator()
        with pytest.raises(ValidationError):
            generator.load_spec(invalid_file)
    
    def test_load_spec_nonexistent_file(self, temp_dir):
        """Test loading a nonexistent file."""
        nonexistent = temp_dir / "nonexistent.yml"
        generator = AgentComposeGenerator()
        
        with pytest.raises(FileNotFoundError):
            generator.load_spec(nonexistent)
    
    def test_generate_to_stdout(self, agent_spec_file, capsys):
        """Test generating to stdout."""
        generator = AgentComposeGenerator()
        
        # Capture stdout
        output = io.StringIO()
        generator.generate(agent_spec_file, output=output)
        
        result = output.getvalue()
        assert result
        
        # Should be valid YAML
        parsed = yaml.safe_load(result)
        assert "services" in parsed
        assert "test_agent" in parsed["services"]
    
    def test_generate_to_file(self, agent_spec_file, temp_dir):
        """Test generating to a file."""
        generator = AgentComposeGenerator()
        output_file = temp_dir / "generated.yml"
        
        with open(output_file, 'w') as f:
            generator.generate(agent_spec_file, output=f)
        
        assert output_file.exists()
        
        # Check content
        with open(output_file) as f:
            content = f.read()
        
        parsed = yaml.safe_load(content)
        assert "services" in parsed
        assert "test_agent" in parsed["services"]
    
    def test_generate_with_config_files(self, complex_spec_file, temp_dir):
        """Test that agent config files are generated."""
        generator = AgentComposeGenerator()
        
        output = io.StringIO()
        generator.generate(complex_spec_file, output=output, output_dir=temp_dir)
        
        # Check that configs directory was created
        configs_dir = temp_dir / "configs"
        assert configs_dir.exists()
        
        # Check that config files were created
        assert (configs_dir / "researcher.yaml").exists()
        assert (configs_dir / "writer.yaml").exists()
    
    def test_generate_unknown_target(self, agent_spec_file):
        """Test generating with an unknown target format."""
        generator = AgentComposeGenerator()
        
        with pytest.raises(ValueError, match="Unknown target"):
            generator.generate(agent_spec_file, target="unknown")
    
    def test_validate_generated_valid(self):
        """Test validation of valid generated content."""
        generator = AgentComposeGenerator()
        
        valid_compose = """
        version: "3.10"
        services:
          test:
            image: test:latest
        """
        
        assert generator.validate_generated(valid_compose)
    
    def test_validate_generated_invalid(self):
        """Test validation of invalid generated content."""
        generator = AgentComposeGenerator()
        
        invalid_compose = """
        invalid: yaml: content
        [malformed
        """
        
        assert not generator.validate_generated(invalid_compose)
    
    def test_available_converters(self):
        """Test that expected converters are available."""
        generator = AgentComposeGenerator()
        
        assert "compose" in generator.converters
        # Future: assert "k8s" in generator.converters
    
    def test_compose_converter_integration(self, agent_spec_file):
        """Test integration with compose converter."""
        generator = AgentComposeGenerator()
        
        output = io.StringIO()
        generator.generate(agent_spec_file, target="compose", output=output)
        
        result = output.getvalue()
        parsed = yaml.safe_load(result)
        
        # Should have docker-compose structure
        assert parsed["version"] == "3.10"
        assert "services" in parsed
        assert "redis" in parsed["services"]
        assert "networks" in parsed
        assert "agent-bus" in parsed["networks"]
    
    def test_spec_with_all_features(self, temp_dir):
        """Test generating from a spec with all supported features."""
        full_spec = {
            "version": "0.1",
            "networks": {"custom": {"driver": "bridge"}},
            "volumes": {"data": {"driver": "local"}},
            "secrets": ["api_key"],
            "agents": {
                "full_featured": {
                    "runtime": "generic",
                    "model": "gpt-4",
                    "goal": "Test all features",
                    "context": ["./data:/data:ro"],
                    "channels": {"in": "input", "out": "output"},
                    "permissions": {
                        "tools": ["web_search"],
                        "egress_allow": ["api.openai.com"],
                        "max_tokens_per_min": 1000,
                        "max_usd_per_hour": 5.0
                    },
                    "depends_on": [],
                    "restart": "always",
                    "healthcheck": {
                        "interval": "30s",
                        "timeout": "10s"
                    },
                    "resources": {
                        "cpus": "1.0",
                        "memory": "1g"
                    }
                }
            }
        }
        
        spec_file = temp_dir / "full.yml"
        with open(spec_file, 'w') as f:
            yaml.dump(full_spec, f)
        
        generator = AgentComposeGenerator()
        output = io.StringIO()
        generator.generate(spec_file, output=output, output_dir=temp_dir)
        
        result = output.getvalue()
        parsed = yaml.safe_load(result)
        
        # Check all features are present
        agent = parsed["services"]["full_featured"]
        
        # Basic properties
        assert agent["image"] == "agent-compose/runtime-generic:0.1.0"
        assert agent["restart"] == "always"
        
        # Environment
        env = agent["environment"]
        assert env["AGENT_NAME"] == "full_featured"
        assert env["MODEL"] == "gpt-4"
        assert env["CHANNEL_IN"] == "input"
        assert env["CHANNEL_OUT"] == "output"
        
        # Resources
        assert "deploy" in agent
        limits = agent["deploy"]["resources"]["limits"]
        assert limits["cpus"] == "1.0"
        assert limits["memory"] == "1g"
        
        # Healthcheck
        assert "healthcheck" in agent
        assert agent["healthcheck"]["interval"] == "30s"
        
        # Volumes
        assert "./data:/data:ro" in agent["volumes"]
        
        # Egress proxy should be present
        assert "egress-proxy" in parsed["services"]
        assert "HTTP_PROXY" in env
    
    def test_error_propagation(self, temp_dir):
        """Test that validation errors are properly propagated."""
        # Create a file with invalid YAML syntax
        bad_file = temp_dir / "bad.yml"
        with open(bad_file, 'w') as f:
            f.write("invalid: yaml: [syntax")
        
        generator = AgentComposeGenerator()
        
        with pytest.raises(Exception):  # Should raise some parsing error
            generator.load_spec(bad_file)