"""Pytest configuration and shared fixtures."""

import json
import tempfile
from pathlib import Path
from typing import Dict, Any

import pytest
import yaml


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test files."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        yield Path(tmp_dir)


@pytest.fixture
def sample_agent_spec():
    """Sample valid agent-compose specification."""
    return {
        "version": "0.1",
        "agents": {
            "test_agent": {
                "runtime": "generic",
                "model": "gpt-3.5-turbo",
                "goal": "Test agent for validation"
            }
        }
    }


@pytest.fixture
def complex_agent_spec():
    """Complex agent-compose specification with all features."""
    return {
        "version": "0.1",
        "networks": {
            "custom_net": {
                "driver": "bridge"
            }
        },
        "volumes": {
            "data_vol": {
                "driver": "local"
            }
        },
        "secrets": ["api_key", "db_password"],
        "agents": {
            "researcher": {
                "runtime": "crewai",
                "model": "gpt-4",
                "goal": "Research information about topics",
                "context": [
                    "./data:/data:ro",
                    "./cache:/cache"
                ],
                "channels": {
                    "in": "research_requests",
                    "out": "research_results"
                },
                "permissions": {
                    "tools": ["web_search", "file_read"],
                    "egress_allow": ["api.openai.com", "wikipedia.org"],
                    "max_tokens_per_min": 15000,
                    "max_usd_per_hour": 10.0
                },
                "restart": "on-failure",
                "healthcheck": {
                    "interval": "30s",
                    "timeout": "10s"
                },
                "resources": {
                    "cpus": "1.0",
                    "memory": "1g"
                }
            },
            "writer": {
                "runtime": "langgraph",
                "model": "claude-3-haiku",
                "goal": "Write articles based on research",
                "channels": {
                    "in": "research_results",
                    "out": "articles"
                },
                "depends_on": ["researcher"],
                "permissions": {
                    "tools": ["document_format"],
                    "max_tokens_per_min": 8000,
                    "max_usd_per_hour": 5.0
                },
                "restart": "always",
                "resources": {
                    "cpus": "0.5",
                    "memory": "512m"
                }
            }
        }
    }


@pytest.fixture
def invalid_agent_spec():
    """Invalid agent-compose specification for error testing."""
    return {
        "version": "0.1",
        "agents": {
            "bad_agent": {
                "runtime": "invalid_runtime",  # Invalid runtime
                "model": "gpt-4"
                # Missing required 'goal' field
            }
        }
    }


@pytest.fixture
def agent_spec_file(temp_dir, sample_agent_spec):
    """Create a temporary agent-compose.yml file."""
    spec_file = temp_dir / "agent-compose.yml"
    with open(spec_file, 'w') as f:
        yaml.dump(sample_agent_spec, f)
    return spec_file


@pytest.fixture
def complex_spec_file(temp_dir, complex_agent_spec):
    """Create a temporary complex agent-compose.yml file."""
    spec_file = temp_dir / "complex-agent-compose.yml"
    with open(spec_file, 'w') as f:
        yaml.dump(complex_agent_spec, f)
    return spec_file


@pytest.fixture
def schema_path():
    """Path to the JSON schema file."""
    return Path(__file__).parent.parent / "schema" / "agent-compose.schema.json"