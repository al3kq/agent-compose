"""Tests for agent-compose converters."""

import tempfile
import yaml
from pathlib import Path

import pytest

from converters.compose import ComposeConverter


class TestComposeConverter:
    """Test the Docker Compose converter."""
    
    def test_simple_conversion(self, sample_agent_spec):
        """Test conversion of a simple specification."""
        converter = ComposeConverter()
        result = converter.convert(sample_agent_spec)
        
        # Should be valid YAML
        parsed = yaml.safe_load(result)
        assert parsed is not None
        
        # Should have required docker-compose structure
        assert "version" in parsed
        assert "services" in parsed
        assert "networks" in parsed
        
        # Should include redis service
        assert "redis" in parsed["services"]
        
        # Should include our agent
        assert "test_agent" in parsed["services"]
    
    def test_complex_conversion(self, complex_agent_spec):
        """Test conversion of a complex specification."""
        converter = ComposeConverter()
        result = converter.convert(complex_agent_spec)
        
        parsed = yaml.safe_load(result)
        
        # Should include all agents
        assert "researcher" in parsed["services"]
        assert "writer" in parsed["services"]
        
        # Should include egress proxy (because permissions.egress_allow exists)
        assert "egress-proxy" in parsed["services"]
        
        # Check agent configuration
        researcher = parsed["services"]["researcher"]
        assert researcher["image"] == "agent-compose/runtime-crewai:0.1.0"
        assert "AGENT_NAME" in researcher["environment"]
        assert researcher["environment"]["AGENT_NAME"] == "researcher"
        assert researcher["environment"]["MODEL"] == "gpt-4"
        
        # Check dependencies
        writer = parsed["services"]["writer"]
        assert "depends_on" in writer
        assert "researcher" in writer["depends_on"]
        
        # Check resources
        assert "deploy" in researcher
        assert "resources" in researcher["deploy"]
        assert researcher["deploy"]["resources"]["limits"]["cpus"] == "1.0"
        assert researcher["deploy"]["resources"]["limits"]["memory"] == "1g"
        
        # Check healthcheck
        assert "healthcheck" in researcher
        assert researcher["healthcheck"]["interval"] == "30s"
        assert researcher["healthcheck"]["timeout"] == "10s"
    
    def test_no_egress_proxy_when_not_needed(self, sample_agent_spec):
        """Test that egress proxy is not included when not needed."""
        converter = ComposeConverter()
        result = converter.convert(sample_agent_spec)
        
        parsed = yaml.safe_load(result)
        assert "egress-proxy" not in parsed["services"]
    
    def test_egress_proxy_when_needed(self):
        """Test that egress proxy is included when agents need external access."""
        spec = {
            "version": "0.1",
            "agents": {
                "test_agent": {
                    "runtime": "generic",
                    "model": "gpt-4",
                    "goal": "Test agent",
                    "permissions": {
                        "egress_allow": ["api.openai.com"]
                    }
                }
            }
        }
        
        converter = ComposeConverter()
        result = converter.convert(spec)
        
        parsed = yaml.safe_load(result)
        assert "egress-proxy" in parsed["services"]
        
        # Agent should have proxy environment variables
        agent = parsed["services"]["test_agent"]
        assert "HTTP_PROXY" in agent["environment"]
        assert "HTTPS_PROXY" in agent["environment"]
    
    def test_channels_configuration(self):
        """Test that channels are properly configured."""
        spec = {
            "version": "0.1",
            "agents": {
                "test_agent": {
                    "runtime": "generic",
                    "model": "gpt-4",
                    "goal": "Test agent",
                    "channels": {
                        "in": "input_channel",
                        "out": "output_channel"
                    }
                }
            }
        }
        
        converter = ComposeConverter()
        result = converter.convert(spec)
        
        parsed = yaml.safe_load(result)
        agent = parsed["services"]["test_agent"]
        
        assert agent["environment"]["CHANNEL_IN"] == "input_channel"
        assert agent["environment"]["CHANNEL_OUT"] == "output_channel"
    
    def test_context_volumes(self):
        """Test that context volumes are mounted correctly."""
        spec = {
            "version": "0.1",
            "agents": {
                "test_agent": {
                    "runtime": "generic",
                    "model": "gpt-4",
                    "goal": "Test agent",
                    "context": [
                        "./data:/data:ro",
                        "./cache:/cache"
                    ]
                }
            }
        }
        
        converter = ComposeConverter()
        result = converter.convert(spec)
        
        parsed = yaml.safe_load(result)
        agent = parsed["services"]["test_agent"]
        
        assert "./data:/data:ro" in agent["volumes"]
        assert "./cache:/cache" in agent["volumes"]
    
    def test_restart_policies(self):
        """Test different restart policies."""
        policies = ["no", "always", "on-failure", "on-timeout", "on-budget-exceeded"]
        
        for policy in policies:
            spec = {
                "version": "0.1",
                "agents": {
                    "test_agent": {
                        "runtime": "generic",
                        "model": "gpt-4",
                        "goal": "Test agent",
                        "restart": policy
                    }
                }
            }
            
            converter = ComposeConverter()
            result = converter.convert(spec)
            
            parsed = yaml.safe_load(result)
            agent = parsed["services"]["test_agent"]
            assert agent["restart"] == policy
    
    def test_networks_and_volumes(self):
        """Test custom networks and volumes."""
        spec = {
            "version": "0.1",
            "networks": {
                "custom_net": {"driver": "bridge"},
                "another_net": {}
            },
            "volumes": {
                "data_vol": {"driver": "local"},
                "cache_vol": {}
            },
            "agents": {
                "test_agent": {
                    "runtime": "generic",
                    "model": "gpt-4",
                    "goal": "Test agent"
                }
            }
        }
        
        converter = ComposeConverter()
        result = converter.convert(spec)
        
        parsed = yaml.safe_load(result)
        
        # Check networks
        assert "custom_net" in parsed["networks"]
        assert "another_net" in parsed["networks"]
        assert parsed["networks"]["another_net"]["driver"] == "bridge"
        
        # Check volumes
        assert "volumes" in parsed
        assert "data_vol" in parsed["volumes"]
        assert "cache_vol" in parsed["volumes"]
        assert parsed["volumes"]["cache_vol"]["driver"] == "local"
    
    def test_write_agent_configs(self, temp_dir, complex_agent_spec):
        """Test writing individual agent configuration files."""
        converter = ComposeConverter()
        converter.write_agent_configs(complex_agent_spec, temp_dir)
        
        configs_dir = temp_dir / "configs"
        assert configs_dir.exists()
        
        # Check that config files were created
        researcher_config = configs_dir / "researcher.yaml"
        writer_config = configs_dir / "writer.yaml"
        
        assert researcher_config.exists()
        assert writer_config.exists()
        
        # Check config content
        with open(researcher_config) as f:
            config = yaml.safe_load(f)
        
        assert config["name"] == "researcher"
        assert config["runtime"] == "crewai"
        assert config["model"] == "gpt-4"
        assert config["goal"] == "Research information about topics"
        assert "channels" in config
        assert "permissions" in config
    
    def test_indent_filter(self):
        """Test the custom indent filter."""
        converter = ComposeConverter()
        
        text = "line1\nline2\nline3"
        
        # Test normal indent
        result = converter._indent_filter(text, 2)
        expected = "line1\n  line2\n  line3"
        assert result == expected
        
        # Test first line indent
        result = converter._indent_filter(text, 2, first=True)
        expected = "  line1\n  line2\n  line3"
        assert result == expected
    
    def test_runtime_image_mapping(self):
        """Test that different runtimes map to correct images."""
        runtimes = ["generic", "crewai", "langgraph"]
        
        for runtime in runtimes:
            spec = {
                "version": "0.1",
                "agents": {
                    "test_agent": {
                        "runtime": runtime,
                        "model": "gpt-4",
                        "goal": "Test agent"
                    }
                }
            }
            
            converter = ComposeConverter()
            result = converter.convert(spec)
            
            parsed = yaml.safe_load(result)
            agent = parsed["services"]["test_agent"]
            expected_image = f"agent-compose/runtime-{runtime}:0.1.0"
            assert agent["image"] == expected_image