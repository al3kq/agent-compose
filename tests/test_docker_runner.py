"""Tests for Docker Compose runner functionality."""

import subprocess
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from cli.docker_runner import DockerComposeRunner


class TestDockerComposeRunner:
    """Test the DockerComposeRunner class."""
    
    def test_init_with_project_name(self, temp_dir):
        """Test initialization with custom project name."""
        compose_file = temp_dir / "docker-compose.yml"
        compose_file.touch()
        
        runner = DockerComposeRunner(compose_file, project_name="test-project")
        
        assert runner.compose_file == compose_file
        assert runner.project_name == "test-project"
    
    def test_init_infer_project_name(self, temp_dir):
        """Test project name inference from directory."""
        compose_file = temp_dir / "docker-compose.yml"
        compose_file.touch()
        
        runner = DockerComposeRunner(compose_file)
        
        # Should use directory name (cleaned up)
        expected = temp_dir.name.lower().replace(' ', '').replace('_', '')
        assert runner.project_name == expected
    
    def test_build_command_basic(self, temp_dir):
        """Test building basic docker compose command."""
        compose_file = temp_dir / "docker-compose.yml"
        compose_file.touch()
        
        runner = DockerComposeRunner(compose_file, project_name="test")
        cmd = runner._build_command("up")
        
        expected = ["docker", "compose", "-f", str(compose_file), "-p", "test", "up"]
        assert cmd == expected
    
    def test_build_command_with_args(self, temp_dir):
        """Test building command with multiple arguments."""
        compose_file = temp_dir / "docker-compose.yml"
        compose_file.touch()
        
        runner = DockerComposeRunner(compose_file, project_name="test")
        cmd = runner._build_command("logs", "-f", "--tail", "100")
        
        expected = ["docker", "compose", "-f", str(compose_file), "-p", "test", "logs", "-f", "--tail", "100"]
        assert cmd == expected
    
    @patch('subprocess.run')
    def test_up_basic(self, mock_run, temp_dir):
        """Test basic docker compose up."""
        compose_file = temp_dir / "docker-compose.yml"
        compose_file.touch()
        
        mock_run.return_value = subprocess.CompletedProcess([], 0)
        
        runner = DockerComposeRunner(compose_file)
        result = runner.up()
        
        mock_run.assert_called_once()
        args = mock_run.call_args[0][0]
        assert "docker" in args
        assert "compose" in args
        assert "up" in args
        assert result.returncode == 0
    
    @patch('subprocess.run')
    def test_up_with_options(self, mock_run, temp_dir):
        """Test docker compose up with options."""
        compose_file = temp_dir / "docker-compose.yml"
        compose_file.touch()
        
        mock_run.return_value = subprocess.CompletedProcess([], 0)
        
        runner = DockerComposeRunner(compose_file)
        runner.up(detach=True, build=True, remove_orphans=False)
        
        args = mock_run.call_args[0][0]
        assert "-d" in args
        assert "--build" in args
        assert "--remove-orphans" not in args
    
    @patch('subprocess.run')
    def test_up_with_scale(self, mock_run, temp_dir):
        """Test docker compose up with service scaling."""
        compose_file = temp_dir / "docker-compose.yml"
        compose_file.touch()
        
        mock_run.return_value = subprocess.CompletedProcess([], 0)
        
        runner = DockerComposeRunner(compose_file)
        runner.up(scale={"worker": 3, "api": 2})
        
        args = mock_run.call_args[0][0]
        assert "--scale" in args
        
        # Should have scale arguments
        scale_indices = [i for i, arg in enumerate(args) if arg == "--scale"]
        assert len(scale_indices) == 2
        
        # Check scale values
        scale_values = [args[i + 1] for i in scale_indices]
        assert "worker=3" in scale_values
        assert "api=2" in scale_values
    
    @patch('subprocess.run')
    def test_down_basic(self, mock_run, temp_dir):
        """Test basic docker compose down."""
        compose_file = temp_dir / "docker-compose.yml"
        compose_file.touch()
        
        mock_run.return_value = subprocess.CompletedProcess([], 0)
        
        runner = DockerComposeRunner(compose_file)
        result = runner.down()
        
        args = mock_run.call_args[0][0]
        assert "down" in args
        assert "--remove-orphans" in args
        assert "-v" not in args
    
    @patch('subprocess.run')
    def test_down_with_volumes(self, mock_run, temp_dir):
        """Test docker compose down with volume removal."""
        compose_file = temp_dir / "docker-compose.yml"
        compose_file.touch()
        
        mock_run.return_value = subprocess.CompletedProcess([], 0)
        
        runner = DockerComposeRunner(compose_file)
        runner.down(volumes=True, remove_orphans=False)
        
        args = mock_run.call_args[0][0]
        assert "down" in args
        assert "-v" in args
        assert "--remove-orphans" not in args
    
    @patch('subprocess.run')
    def test_logs_basic(self, mock_run, temp_dir):
        """Test basic docker compose logs."""
        compose_file = temp_dir / "docker-compose.yml"
        compose_file.touch()
        
        mock_run.return_value = subprocess.CompletedProcess([], 0)
        
        runner = DockerComposeRunner(compose_file)
        runner.logs()
        
        args = mock_run.call_args[0][0]
        assert "logs" in args
    
    @patch('subprocess.run')
    def test_logs_with_options(self, mock_run, temp_dir):
        """Test docker compose logs with options."""
        compose_file = temp_dir / "docker-compose.yml"
        compose_file.touch()
        
        mock_run.return_value = subprocess.CompletedProcess([], 0)
        
        runner = DockerComposeRunner(compose_file)
        runner.logs(services=["agent1", "agent2"], follow=True, tail=50)
        
        args = mock_run.call_args[0][0]
        assert "logs" in args
        assert "-f" in args
        assert "--tail" in args
        assert "50" in args
        assert "agent1" in args
        assert "agent2" in args
    
    @patch('subprocess.run')
    def test_ps_basic(self, mock_run, temp_dir):
        """Test basic docker compose ps."""
        compose_file = temp_dir / "docker-compose.yml"
        compose_file.touch()
        
        mock_run.return_value = subprocess.CompletedProcess([], 0)
        
        runner = DockerComposeRunner(compose_file)
        runner.ps()
        
        args = mock_run.call_args[0][0]
        assert "ps" in args
        assert "-a" not in args
    
    @patch('subprocess.run')
    def test_ps_all(self, mock_run, temp_dir):
        """Test docker compose ps with all containers."""
        compose_file = temp_dir / "docker-compose.yml"
        compose_file.touch()
        
        mock_run.return_value = subprocess.CompletedProcess([], 0)
        
        runner = DockerComposeRunner(compose_file)
        runner.ps(all=True)
        
        args = mock_run.call_args[0][0]
        assert "ps" in args
        assert "-a" in args
    
    @patch('subprocess.run')
    def test_config_basic(self, mock_run, temp_dir):
        """Test basic docker compose config."""
        compose_file = temp_dir / "docker-compose.yml"
        compose_file.touch()
        
        mock_run.return_value = subprocess.CompletedProcess([], 0)
        
        runner = DockerComposeRunner(compose_file)
        runner.config()
        
        args = mock_run.call_args[0][0]
        assert "config" in args
        assert "-q" not in args
    
    @patch('subprocess.run')
    def test_config_quiet(self, mock_run, temp_dir):
        """Test docker compose config in quiet mode."""
        compose_file = temp_dir / "docker-compose.yml"
        compose_file.touch()
        
        mock_run.return_value = subprocess.CompletedProcess([], 0)
        
        runner = DockerComposeRunner(compose_file)
        runner.config(quiet=True)
        
        args = mock_run.call_args[0][0]
        assert "config" in args
        assert "-q" in args
    
    @patch('subprocess.run')
    def test_environment_variables(self, mock_run, temp_dir):
        """Test that proper environment variables are set."""
        compose_file = temp_dir / "docker-compose.yml"
        compose_file.touch()
        
        mock_run.return_value = subprocess.CompletedProcess([], 0)
        
        runner = DockerComposeRunner(compose_file)
        runner.up()
        
        # Check that environment was passed correctly
        call_args = mock_run.call_args
        env = call_args[1]['env']
        
        assert 'DOCKER_BUILDKIT' in env
        assert env['DOCKER_BUILDKIT'] == '1'
        assert 'COMPOSE_DOCKER_CLI_BUILD' in env
        assert env['COMPOSE_DOCKER_CLI_BUILD'] == '1'
    
    @patch('subprocess.run')
    def test_check_docker_available_success(self, mock_run):
        """Test checking Docker availability when it's available."""
        mock_run.return_value = subprocess.CompletedProcess([], 0)
        
        runner = DockerComposeRunner(Path("dummy"))
        assert runner.check_docker_available()
        
        args = mock_run.call_args[0][0]
        assert args == ["docker", "compose", "version"]
    
    @patch('subprocess.run')
    def test_check_docker_available_failure(self, mock_run):
        """Test checking Docker availability when it fails."""
        mock_run.return_value = subprocess.CompletedProcess([], 1)
        
        runner = DockerComposeRunner(Path("dummy"))
        assert not runner.check_docker_available()
    
    @patch('subprocess.run')
    def test_check_docker_available_not_found(self, mock_run):
        """Test checking Docker availability when docker is not found."""
        mock_run.side_effect = FileNotFoundError()
        
        runner = DockerComposeRunner(Path("dummy"))
        assert not runner.check_docker_available()
    
    @patch('subprocess.run')
    def test_run_method_configuration(self, mock_run, temp_dir):
        """Test that _run method is configured correctly."""
        compose_file = temp_dir / "docker-compose.yml"
        compose_file.touch()
        
        mock_run.return_value = subprocess.CompletedProcess([], 0)
        
        runner = DockerComposeRunner(compose_file)
        runner.up()
        
        # Check subprocess.run call configuration
        call_kwargs = mock_run.call_args[1]
        assert call_kwargs['text'] is True
        assert call_kwargs['capture_output'] is False  # Should stream to terminal