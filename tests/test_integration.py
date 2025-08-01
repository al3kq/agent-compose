"""Integration tests for agent-compose end-to-end functionality."""

import subprocess
import tempfile
from pathlib import Path

import pytest
import yaml

from cli.generator import AgentComposeGenerator
from cli.validate import AgentComposeValidator
from converters.compose import ComposeConverter


class TestEndToEndIntegration:
    """Test complete end-to-end workflows."""
    
    def test_complete_pipeline_simple(self, temp_dir):
        """Test complete pipeline with a simple specification."""
        # 1. Create a valid spec
        spec = {
            "version": "0.1",
            "agents": {
                "simple_agent": {
                    "runtime": "generic",
                    "model": "gpt-3.5-turbo",
                    "goal": "Simple test agent"
                }
            }
        }
        
        spec_file = temp_dir / "agent-compose.yml"
        with open(spec_file, 'w') as f:
            yaml.dump(spec, f)
        
        # 2. Validate
        validator = AgentComposeValidator()
        loaded_spec = validator.validate_file(spec_file)
        assert loaded_spec == spec
        
        # 3. Generate
        generator = AgentComposeGenerator()
        output_file = temp_dir / "docker-compose.yml"
        
        with open(output_file, 'w') as f:
            generator.generate(spec_file, output=f, output_dir=temp_dir)
        
        # 4. Verify generated content
        assert output_file.exists()
        
        with open(output_file) as f:
            compose_content = yaml.safe_load(f)
        
        # Should have proper structure
        assert compose_content["version"] == "3.10"
        assert "services" in compose_content
        assert "simple_agent" in compose_content["services"]
        assert "redis" in compose_content["services"]
        assert "networks" in compose_content
        
        # 5. Verify config files
        configs_dir = temp_dir / "configs"
        assert configs_dir.exists()
        
        agent_config = configs_dir / "simple_agent.yaml"
        assert agent_config.exists()
        
        with open(agent_config) as f:
            config = yaml.safe_load(f)
        
        assert config["name"] == "simple_agent"
        assert config["runtime"] == "generic"
        assert config["model"] == "gpt-3.5-turbo"
    
    def test_complete_pipeline_complex(self, temp_dir):
        """Test complete pipeline with a complex specification."""
        spec = {
            "version": "0.1",
            "networks": {
                "backend": {"driver": "bridge"}
            },
            "volumes": {
                "shared_data": {"driver": "local"}
            },
            "agents": {
                "researcher": {
                    "runtime": "crewai",
                    "model": "gpt-4",
                    "goal": "Research topics thoroughly",
                    "context": ["./data:/data:ro"],
                    "channels": {
                        "in": "research_requests",
                        "out": "research_results"
                    },
                    "permissions": {
                        "tools": ["web_search", "file_read"],
                        "egress_allow": ["api.openai.com", "wikipedia.org"],
                        "max_tokens_per_min": 5000,
                        "max_usd_per_hour": 10.0
                    },
                    "restart": "on-failure",
                    "resources": {
                        "cpus": "1.0",
                        "memory": "1g"
                    },
                    "healthcheck": {
                        "interval": "30s",
                        "timeout": "10s"
                    }
                },
                "analyzer": {
                    "runtime": "langgraph",
                    "model": "claude-3-haiku",
                    "goal": "Analyze research data",
                    "channels": {
                        "in": "research_results",
                        "out": "analysis_results"
                    },
                    "depends_on": ["researcher"],
                    "permissions": {
                        "tools": ["data_analysis"],
                        "max_tokens_per_min": 3000
                    },
                    "resources": {
                        "cpus": "0.5",
                        "memory": "512m"
                    }
                },
                "reporter": {
                    "runtime": "generic",
                    "model": "gpt-3.5-turbo",
                    "goal": "Generate reports from analysis",
                    "channels": {
                        "in": "analysis_results",
                        "out": "final_reports"
                    },
                    "depends_on": ["analyzer"]
                }
            }
        }
        
        spec_file = temp_dir / "complex-agent-compose.yml"
        with open(spec_file, 'w') as f:
            yaml.dump(spec, f)
        
        # Complete pipeline
        generator = AgentComposeGenerator()
        output_file = temp_dir / "docker-compose.yml"
        
        with open(output_file, 'w') as f:
            generator.generate(spec_file, output=f, output_dir=temp_dir)
        
        # Verify complex features
        with open(output_file) as f:
            compose = yaml.safe_load(f)
        
        # All agents present
        services = compose["services"]
        assert "researcher" in services
        assert "analyzer" in services
        assert "reporter" in services
        
        # Egress proxy (because researcher has egress_allow)
        assert "egress-proxy" in services
        
        # Dependencies
        assert "depends_on" in services["analyzer"]
        assert "researcher" in services["analyzer"]["depends_on"]
        assert "depends_on" in services["reporter"]
        assert "analyzer" in services["reporter"]["depends_on"]
        
        # Resources
        researcher = services["researcher"]
        assert "deploy" in researcher
        assert researcher["deploy"]["resources"]["limits"]["cpus"] == "1.0"
        assert researcher["deploy"]["resources"]["limits"]["memory"] == "1g"
        
        # Healthcheck
        assert "healthcheck" in researcher
        assert researcher["healthcheck"]["interval"] == "30s"
        
        # Channels
        env = researcher["environment"]
        assert env["CHANNEL_IN"] == "research_requests"
        assert env["CHANNEL_OUT"] == "research_results"
        
        # Networks and volumes
        assert "backend" in compose["networks"]
        assert "volumes" in compose
        assert "shared_data" in compose["volumes"]
        
        # Config files for all agents
        configs_dir = temp_dir / "configs"
        assert (configs_dir / "researcher.yaml").exists()
        assert (configs_dir / "analyzer.yaml").exists()
        assert (configs_dir / "reporter.yaml").exists()
    
    def test_error_handling_pipeline(self, temp_dir):
        """Test error handling throughout the pipeline."""
        # Invalid spec
        invalid_spec = {
            "version": "invalid_version",
            "agents": {
                "bad_agent": {
                    "runtime": "nonexistent_runtime",
                    "model": "gpt-4"
                    # Missing goal
                }
            }
        }
        
        spec_file = temp_dir / "invalid.yml"
        with open(spec_file, 'w') as f:
            yaml.dump(invalid_spec, f)
        
        # Should fail validation
        generator = AgentComposeGenerator()
        
        with pytest.raises(Exception):  # Could be ValidationError or other
            generator.load_spec(spec_file)
    
    def test_yaml_syntax_error_handling(self, temp_dir):
        """Test handling of malformed YAML files."""
        bad_file = temp_dir / "malformed.yml"
        with open(bad_file, 'w') as f:
            f.write("invalid: yaml: [syntax error")
        
        generator = AgentComposeGenerator()
        
        with pytest.raises(Exception):
            generator.load_spec(bad_file)
    
    def test_converter_consistency(self, complex_agent_spec):
        """Test that converter produces consistent output."""
        converter = ComposeConverter()
        
        # Generate twice
        result1 = converter.convert(complex_agent_spec)
        result2 = converter.convert(complex_agent_spec)
        
        # Should be identical
        assert result1 == result2
        
        # Both should be valid YAML
        parsed1 = yaml.safe_load(result1)
        parsed2 = yaml.safe_load(result2)
        assert parsed1 == parsed2
    
    def test_config_file_generation_consistency(self, temp_dir, complex_agent_spec):
        """Test that config file generation is consistent."""
        converter = ComposeConverter()
        
        # Generate configs twice
        converter.write_agent_configs(complex_agent_spec, temp_dir)
        
        configs_dir = temp_dir / "configs"
        researcher_config = configs_dir / "researcher.yaml"
        
        # Read first generation
        with open(researcher_config) as f:
            config1 = yaml.safe_load(f)
        
        # Generate again
        converter.write_agent_configs(complex_agent_spec, temp_dir)
        
        # Read second generation
        with open(researcher_config) as f:
            config2 = yaml.safe_load(f)
        
        # Should be identical
        assert config1 == config2
    
    def test_schema_version_compatibility(self, temp_dir):
        """Test handling of different schema versions."""
        # Current supported version
        spec_01 = {
            "version": "0.1",
            "agents": {
                "test": {
                    "runtime": "generic",
                    "model": "gpt-4",
                    "goal": "test"
                }
            }
        }
        
        spec_file = temp_dir / "v01.yml"
        with open(spec_file, 'w') as f:
            yaml.dump(spec_01, f)
        
        # Should validate successfully
        validator = AgentComposeValidator()
        validator.validate_file(spec_file)
        
        # Future version (should fail)
        spec_future = {
            "version": "999.0",
            "agents": {
                "test": {
                    "runtime": "generic",
                    "model": "gpt-4",
                    "goal": "test"
                }
            }
        }
        
        spec_file_future = temp_dir / "vfuture.yml"
        with open(spec_file_future, 'w') as f:
            yaml.dump(spec_future, f)
        
        # Should fail validation (version pattern is \\d+\\.\\d+)
        with pytest.raises(Exception):
            validator.validate_file(spec_file_future)
    
    @pytest.mark.skipif(
        subprocess.run(["docker", "compose", "version"], capture_output=True).returncode != 0,
        reason="Docker Compose not available"
    )
    def test_docker_compose_validation(self, temp_dir, sample_agent_spec):
        """Test that generated docker-compose.yml is valid according to Docker."""
        spec_file = temp_dir / "agent-compose.yml"
        with open(spec_file, 'w') as f:
            yaml.dump(sample_agent_spec, f)
        
        # Generate docker-compose.yml
        generator = AgentComposeGenerator()
        output_file = temp_dir / "docker-compose.yml"
        
        with open(output_file, 'w') as f:
            generator.generate(spec_file, output=f, output_dir=temp_dir)
        
        # Validate with docker compose config
        result = subprocess.run(
            ["docker", "compose", "-f", str(output_file), "config", "-q"],
            capture_output=True,
            text=True,
            cwd=temp_dir
        )
        
        assert result.returncode == 0, f"Docker validation failed: {result.stderr}"
    
    def test_large_specification(self, temp_dir):
        """Test handling of large specifications with many agents."""
        # Create a large spec with many agents
        agents = {}
        for i in range(20):
            agents[f"agent_{i:02d}"] = {
                "runtime": "generic",
                "model": f"gpt-{3 + (i % 2)}.5-turbo",
                "goal": f"Agent {i} goal",
                "channels": {
                    "in": f"input_{i}",
                    "out": f"output_{i}"
                },
                "permissions": {
                    "max_tokens_per_min": 1000 + i * 100,
                    "max_usd_per_hour": 1.0 + i * 0.1
                },
                "resources": {
                    "cpus": "0.5",
                    "memory": f"{512 + i * 64}m"
                }
            }
            
            # Add dependencies for some agents
            if i > 0 and i % 3 == 0:
                agents[f"agent_{i:02d}"]["depends_on"] = [f"agent_{i-1:02d}"]
        
        large_spec = {
            "version": "0.1",
            "agents": agents
        }
        
        spec_file = temp_dir / "large.yml"
        with open(spec_file, 'w') as f:
            yaml.dump(large_spec, f)
        
        # Should handle large specs
        generator = AgentComposeGenerator()
        output_file = temp_dir / "docker-compose.yml"
        
        with open(output_file, 'w') as f:
            generator.generate(spec_file, output=f, output_dir=temp_dir)
        
        # Verify all agents are present
        with open(output_file) as f:
            compose = yaml.safe_load(f)
        
        services = compose["services"]
        
        # Should have all 20 agents plus redis
        assert len([s for s in services.keys() if s.startswith("agent_")]) == 20
        assert "redis" in services
        
        # Check a few specific agents
        assert "agent_00" in services
        assert "agent_19" in services
        
        # Check dependencies
        assert "depends_on" in services["agent_03"]
        assert "agent_02" in services["agent_03"]["depends_on"]