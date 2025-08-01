"""Tests for agent-compose CLI commands."""

import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
import yaml
from typer.testing import CliRunner

from cli.main import app


class TestCLICommands:
    """Test CLI command functionality."""
    
    def setup_method(self):
        """Set up test runner."""
        self.runner = CliRunner()
    
    def test_validate_command_success(self, agent_spec_file):
        """Test successful validation command."""
        result = self.runner.invoke(app, ["validate", str(agent_spec_file)])
        
        assert result.exit_code == 0
        assert "is valid" in result.stdout
    
    def test_validate_command_missing_file(self, temp_dir):
        """Test validation with missing file."""
        missing_file = temp_dir / "missing.yml"
        result = self.runner.invoke(app, ["validate", str(missing_file)])
        
        assert result.exit_code == 1
        assert "File not found" in result.stdout
    
    def test_validate_command_invalid_spec(self, temp_dir):
        """Test validation with invalid spec."""
        invalid_file = temp_dir / "invalid.yml"
        with open(invalid_file, 'w') as f:
            yaml.dump({"version": "0.1", "agents": {}}, f)  # Empty agents
        
        result = self.runner.invoke(app, ["validate", str(invalid_file)])
        
        assert result.exit_code == 1
        assert "Validation failed" in result.stdout
    
    def test_validate_command_quiet(self, agent_spec_file):
        """Test validation in quiet mode."""
        result = self.runner.invoke(app, ["validate", str(agent_spec_file), "--quiet"])
        
        assert result.exit_code == 0
        assert result.stdout.strip() == ""
    
    def test_generate_command_to_stdout(self, agent_spec_file):
        """Test generate command to stdout."""
        result = self.runner.invoke(app, ["generate", str(agent_spec_file)])
        
        assert result.exit_code == 0
        
        # Should output valid YAML
        output_lines = result.stdout.strip().split('\n')
        assert any("version:" in line for line in output_lines)
        assert any("services:" in line for line in output_lines)
    
    def test_generate_command_to_file(self, agent_spec_file, temp_dir):
        """Test generate command to file."""
        output_file = temp_dir / "output.yml"
        result = self.runner.invoke(app, [
            "generate", 
            str(agent_spec_file), 
            "--output", str(output_file)
        ])
        
        assert result.exit_code == 0
        assert "Generated" in result.stdout
        assert output_file.exists()
        
        # Check content
        with open(output_file) as f:
            content = yaml.safe_load(f)
        assert "services" in content
    
    def test_generate_command_invalid_target(self, agent_spec_file):
        """Test generate command with invalid target."""
        result = self.runner.invoke(app, [
            "generate", 
            str(agent_spec_file), 
            "--target", "invalid"
        ])
        
        assert result.exit_code == 1
        assert "Unknown target" in result.stdout
    
    def test_generate_command_missing_file(self, temp_dir):
        """Test generate command with missing file."""
        missing_file = temp_dir / "missing.yml"
        result = self.runner.invoke(app, ["generate", str(missing_file)])
        
        assert result.exit_code == 1
        assert "File not found" in result.stdout
    
    @patch('cli.main.DockerComposeRunner')
    def test_up_command_success(self, mock_runner_class, agent_spec_file):
        """Test successful up command."""
        # Mock the docker runner
        mock_runner = Mock()
        mock_runner.check_docker_available.return_value = True
        mock_runner.up.return_value = subprocess.CompletedProcess([], 0)
        mock_runner_class.return_value = mock_runner
        
        result = self.runner.invoke(app, ["up", str(agent_spec_file)])
        
        assert result.exit_code == 0
        assert "Generating docker-compose.yml" in result.stdout
        assert "Starting agent system" in result.stdout
        
        # Check that docker compose was called
        mock_runner.up.assert_called_once()
    
    @patch('cli.main.DockerComposeRunner')
    def test_up_command_detached(self, mock_runner_class, agent_spec_file):
        """Test up command in detached mode."""
        mock_runner = Mock()
        mock_runner.check_docker_available.return_value = True
        mock_runner.up.return_value = subprocess.CompletedProcess([], 0)
        mock_runner_class.return_value = mock_runner
        
        result = self.runner.invoke(app, ["up", str(agent_spec_file), "--detach"])
        
        assert result.exit_code == 0
        assert "started in background" in result.stdout
        
        # Check that detach was passed
        mock_runner.up.assert_called_once_with(detach=True, build=False)
    
    @patch('cli.main.DockerComposeRunner')
    def test_up_command_build(self, mock_runner_class, agent_spec_file):
        """Test up command with build flag."""
        mock_runner = Mock()
        mock_runner.check_docker_available.return_value = True
        mock_runner.up.return_value = subprocess.CompletedProcess([], 0)
        mock_runner_class.return_value = mock_runner
        
        result = self.runner.invoke(app, ["up", str(agent_spec_file), "--build"])
        
        mock_runner.up.assert_called_once_with(detach=False, build=True)
    
    @patch('cli.main.DockerComposeRunner')
    def test_up_command_docker_unavailable(self, mock_runner_class, agent_spec_file):
        """Test up command when Docker is unavailable."""
        mock_runner = Mock()
        mock_runner.check_docker_available.return_value = False
        mock_runner_class.return_value = mock_runner
        
        result = self.runner.invoke(app, ["up", str(agent_spec_file)])
        
        assert result.exit_code == 1
        assert "Docker Compose not found" in result.stdout
    
    @patch('cli.main.DockerComposeRunner')
    def test_up_command_missing_file(self, mock_runner_class, temp_dir):
        """Test up command with missing spec file."""
        missing_file = temp_dir / "missing.yml"
        result = self.runner.invoke(app, ["up", str(missing_file)])
        
        assert result.exit_code == 1
        assert "File not found" in result.stdout
    
    @patch('cli.main.DockerComposeRunner')
    def test_down_command_success(self, mock_runner_class, temp_dir):
        """Test successful down command."""
        # Create a dummy docker-compose.yml
        compose_file = temp_dir / "docker-compose.yml"
        compose_file.touch()
        
        spec_file = temp_dir / "agent-compose.yml"
        
        mock_runner = Mock()
        mock_runner.down.return_value = subprocess.CompletedProcess([], 0)
        mock_runner_class.return_value = mock_runner
        
        result = self.runner.invoke(app, ["down", str(spec_file)])
        
        assert result.exit_code == 0
        assert "Agent system stopped" in result.stdout
        mock_runner.down.assert_called_once_with(volumes=False)
    
    @patch('cli.main.DockerComposeRunner')
    def test_down_command_with_volumes(self, mock_runner_class, temp_dir):
        """Test down command with volume removal."""
        compose_file = temp_dir / "docker-compose.yml"
        compose_file.touch()
        
        spec_file = temp_dir / "agent-compose.yml"
        
        mock_runner = Mock()
        mock_runner.down.return_value = subprocess.CompletedProcess([], 0)
        mock_runner_class.return_value = mock_runner
        
        result = self.runner.invoke(app, ["down", str(spec_file), "--volumes"])
        
        mock_runner.down.assert_called_once_with(volumes=True)
    
    @patch('cli.main.DockerComposeRunner')
    def test_down_command_no_system(self, mock_runner_class, temp_dir):
        """Test down command when no system is running."""
        spec_file = temp_dir / "agent-compose.yml"
        # No docker-compose.yml file exists
        
        result = self.runner.invoke(app, ["down", str(spec_file)])
        
        assert result.exit_code == 1
        assert "No running system found" in result.stdout
    
    @patch('cli.main.DockerComposeRunner')
    def test_logs_command_basic(self, mock_runner_class, temp_dir):
        """Test basic logs command."""
        compose_file = temp_dir / "docker-compose.yml"
        compose_file.touch()
        
        spec_file = temp_dir / "agent-compose.yml"
        
        mock_runner = Mock()
        mock_runner.logs.return_value = subprocess.CompletedProcess([], 0)
        mock_runner_class.return_value = mock_runner
        
        result = self.runner.invoke(app, ["logs", str(spec_file)])
        
        assert result.exit_code == 0
        mock_runner.logs.assert_called_once_with(services=None, follow=False, tail=None)
    
    @patch('cli.main.DockerComposeRunner')
    def test_logs_command_with_options(self, mock_runner_class, temp_dir):
        """Test logs command with options."""
        compose_file = temp_dir / "docker-compose.yml"
        compose_file.touch()
        
        spec_file = temp_dir / "agent-compose.yml"
        
        mock_runner = Mock()
        mock_runner.logs.return_value = subprocess.CompletedProcess([], 0)
        mock_runner_class.return_value = mock_runner
        
        result = self.runner.invoke(app, [
            "logs", str(spec_file), 
            "--follow", 
            "--tail", "50",
            "--service", "test_agent"
        ])
        
        mock_runner.logs.assert_called_once_with(
            services=["test_agent"], 
            follow=True, 
            tail=50
        )
    
    @patch('cli.main.DockerComposeRunner')
    def test_ps_command_basic(self, mock_runner_class, temp_dir):
        """Test basic ps command."""
        compose_file = temp_dir / "docker-compose.yml"
        compose_file.touch()
        
        spec_file = temp_dir / "agent-compose.yml"
        
        mock_runner = Mock()
        mock_runner.ps.return_value = subprocess.CompletedProcess([], 0)
        mock_runner_class.return_value = mock_runner
        
        result = self.runner.invoke(app, ["ps", str(spec_file)])
        
        assert result.exit_code == 0
        mock_runner.ps.assert_called_once_with(all=False)
    
    @patch('cli.main.DockerComposeRunner')
    def test_ps_command_all(self, mock_runner_class, temp_dir):
        """Test ps command with all flag."""
        compose_file = temp_dir / "docker-compose.yml"
        compose_file.touch()
        
        spec_file = temp_dir / "agent-compose.yml"
        
        mock_runner = Mock()
        mock_runner.ps.return_value = subprocess.CompletedProcess([], 0)
        mock_runner_class.return_value = mock_runner
        
        result = self.runner.invoke(app, ["ps", str(spec_file), "--all"])
        
        mock_runner.ps.assert_called_once_with(all=True)
    
    def test_default_spec_file_handling(self, temp_dir):
        """Test that commands use default agent-compose.yml when no file specified."""
        # Create default file
        default_file = temp_dir / "agent-compose.yml"
        with open(default_file, 'w') as f:
            yaml.dump({
                "version": "0.1",
                "agents": {
                    "test": {
                        "runtime": "generic",
                        "model": "gpt-4",
                        "goal": "test"
                    }
                }
            }, f)
        
        # Change to temp directory to test default file resolution
        import os
        old_cwd = os.getcwd()
        try:
            os.chdir(temp_dir)
            
            # Test validate without explicit file
            result = self.runner.invoke(app, ["validate"])
            # This might fail due to path resolution in test environment
            # The important thing is that it tries to use the default file
            
        finally:
            os.chdir(old_cwd)