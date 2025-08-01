"""Docker Compose execution wrapper."""

import os
import subprocess
import sys
from pathlib import Path
from typing import List, Optional


class DockerComposeRunner:
    """Manages Docker Compose operations for agent-compose."""
    
    def __init__(self, compose_file: Path, project_name: Optional[str] = None):
        self.compose_file = compose_file
        self.project_name = project_name or self._infer_project_name()
    
    def _infer_project_name(self) -> str:
        """Infer project name from directory."""
        return self.compose_file.parent.name.lower().replace(' ', '').replace('_', '')
    
    def _build_command(self, *args: str) -> List[str]:
        """Build docker compose command with common options."""
        cmd = ['docker', 'compose']
        
        # Add file and project options
        cmd.extend(['-f', str(self.compose_file)])
        if self.project_name:
            cmd.extend(['-p', self.project_name])
        
        # Add subcommand and arguments
        cmd.extend(args)
        return cmd
    
    def up(
        self,
        detach: bool = False,
        build: bool = False,
        remove_orphans: bool = True,
        scale: Optional[dict] = None
    ) -> subprocess.CompletedProcess:
        """Run docker compose up."""
        args = ['up']
        
        if detach:
            args.append('-d')
        if build:
            args.append('--build')
        if remove_orphans:
            args.append('--remove-orphans')
        
        # Add scale options
        if scale:
            for service, count in scale.items():
                args.extend(['--scale', f'{service}={count}'])
        
        return self._run(args)
    
    def down(self, volumes: bool = False, remove_orphans: bool = True) -> subprocess.CompletedProcess:
        """Run docker compose down."""
        args = ['down']
        
        if volumes:
            args.append('-v')
        if remove_orphans:
            args.append('--remove-orphans')
        
        return self._run(args)
    
    def logs(
        self,
        services: Optional[List[str]] = None,
        follow: bool = False,
        tail: Optional[int] = None
    ) -> subprocess.CompletedProcess:
        """Run docker compose logs."""
        args = ['logs']
        
        if follow:
            args.append('-f')
        if tail is not None:
            args.extend(['--tail', str(tail)])
        
        if services:
            args.extend(services)
        
        return self._run(args)
    
    def ps(self, all: bool = False) -> subprocess.CompletedProcess:
        """Run docker compose ps."""
        args = ['ps']
        if all:
            args.append('-a')
        
        return self._run(args)
    
    def config(self, quiet: bool = False) -> subprocess.CompletedProcess:
        """Run docker compose config to validate and view configuration."""
        args = ['config']
        if quiet:
            args.append('-q')
        
        return self._run(args)
    
    def _run(self, args: List[str]) -> subprocess.CompletedProcess:
        """Execute docker compose command."""
        cmd = self._build_command(*args)
        
        # Set environment to ensure docker compose uses BuildKit
        env = os.environ.copy()
        env['DOCKER_BUILDKIT'] = '1'
        env['COMPOSE_DOCKER_CLI_BUILD'] = '1'
        
        return subprocess.run(
            cmd,
            env=env,
            text=True,
            capture_output=False  # Let output stream to terminal
        )
    
    def check_docker_available(self) -> bool:
        """Check if Docker and Docker Compose are available."""
        try:
            result = subprocess.run(
                ['docker', 'compose', 'version'],
                capture_output=True,
                text=True
            )
            return result.returncode == 0
        except FileNotFoundError:
            return False

