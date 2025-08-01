"""Agent Compose CLI - Orchestrate multi-agent systems with ease."""

import sys
from pathlib import Path
from typing import Optional

import typer
from jsonschema import ValidationError
from rich.console import Console
from rich.syntax import Syntax

from cli.docker_runner import DockerComposeRunner
from cli.generator import AgentComposeGenerator
from cli.validate import format_validation_error
from cli.test_command import test_workflow

app = typer.Typer(
    name="agent-compose",
    help="Orchestrate multi-agent AI systems using declarative YAML specifications.",
    add_completion=False
)
console = Console()


@app.command()
def validate(
    spec_file: Path = typer.Argument(..., help="Path to agent-compose.yml file"),
    quiet: bool = typer.Option(False, "-q", "--quiet", help="Suppress success output")
):
    """Validate an agent-compose specification file."""
    if not spec_file.exists():
        console.print(f"[red]Error:[/red] File not found: {spec_file}")
        raise typer.Exit(1)
    
    generator = AgentComposeGenerator()
    
    try:
        generator.load_spec(spec_file)
        if not quiet:
            console.print(f"[green]✓[/green] {spec_file} is valid")
    except ValidationError as e:
        console.print(f"[red]✗[/red] Validation failed for {spec_file}:")
        console.print(format_validation_error(e))
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


@app.command()
def generate(
    spec_file: Path = typer.Argument(..., help="Path to agent-compose.yml file"),
    output: Optional[Path] = typer.Option(None, "-o", "--output", help="Output file (default: stdout)"),
    target: str = typer.Option("compose", "-t", "--target", help="Target format"),
):
    """Generate docker-compose.yml from agent-compose specification."""
    if not spec_file.exists():
        console.print(f"[red]Error:[/red] File not found: {spec_file}")
        raise typer.Exit(1)
    
    generator = AgentComposeGenerator()
    
    try:
        # Determine output stream
        if output:
            output_file = open(output, 'w')
            output_stream = output_file
        else:
            output_stream = None  # Will use stdout
        
        # Generate configuration
        generator.generate(
            spec_path=spec_file,
            target=target,
            output=output_stream,
            output_dir=spec_file.parent
        )
        
        # Close file if we opened one
        if output:
            output_file.close()
            console.print(f"[green]✓[/green] Generated {output}")
    
    except ValidationError as e:
        console.print(f"[red]✗[/red] Validation failed:")
        console.print(format_validation_error(e))
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


@app.command()
def up(
    spec_file: Path = typer.Argument("agent-compose.yml", help="Path to agent-compose.yml file"),
    detach: bool = typer.Option(False, "-d", "--detach", help="Run in background"),
    build: bool = typer.Option(False, "--build", help="Build images before starting"),
):
    """Start agents defined in agent-compose.yml."""
    if not spec_file.exists():
        console.print(f"[red]Error:[/red] File not found: {spec_file}")
        raise typer.Exit(1)
    
    # Generate docker-compose.yml
    compose_file = spec_file.parent / "docker-compose.yml"
    generator = AgentComposeGenerator()
    
    try:
        console.print(f"[blue]→[/blue] Generating docker-compose.yml...")
        with open(compose_file, 'w') as f:
            generator.generate(spec_file, output=f)
        
        # Run docker compose up
        runner = DockerComposeRunner(compose_file)
        
        if not runner.check_docker_available():
            console.print("[red]Error:[/red] Docker Compose not found. Please install Docker.")
            raise typer.Exit(1)
        
        console.print(f"[blue]→[/blue] Starting agent system...")
        result = runner.up(detach=detach, build=build)
        
        if result.returncode != 0:
            raise typer.Exit(result.returncode)
        
        if detach:
            console.print("[green]✓[/green] Agent system started in background")
            console.print("  Use 'agent-compose logs' to view output")
            console.print("  Use 'agent-compose down' to stop")
    
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


@app.command()
def down(
    spec_file: Path = typer.Argument("agent-compose.yml", help="Path to agent-compose.yml file"),
    volumes: bool = typer.Option(False, "-v", "--volumes", help="Remove volumes"),
):
    """Stop and remove agents."""
    compose_file = spec_file.parent / "docker-compose.yml"
    
    if not compose_file.exists():
        console.print("[red]Error:[/red] No running system found")
        console.print("  Run 'agent-compose up' first")
        raise typer.Exit(1)
    
    runner = DockerComposeRunner(compose_file)
    console.print("[blue]→[/blue] Stopping agent system...")
    
    result = runner.down(volumes=volumes)
    if result.returncode == 0:
        console.print("[green]✓[/green] Agent system stopped")
    else:
        raise typer.Exit(result.returncode)


@app.command()
def logs(
    spec_file: Path = typer.Argument("agent-compose.yml", help="Path to agent-compose.yml file"),
    follow: bool = typer.Option(False, "-f", "--follow", help="Follow log output"),
    tail: Optional[int] = typer.Option(None, "--tail", help="Number of lines to show"),
    service: Optional[str] = typer.Option(None, help="Show logs for specific agent"),
):
    """View agent logs."""
    compose_file = spec_file.parent / "docker-compose.yml"
    
    if not compose_file.exists():
        console.print("[red]Error:[/red] No running system found")
        raise typer.Exit(1)
    
    runner = DockerComposeRunner(compose_file)
    services = [service] if service else None
    
    result = runner.logs(services=services, follow=follow, tail=tail)
    raise typer.Exit(result.returncode)


@app.command()
def ps(
    spec_file: Path = typer.Argument("agent-compose.yml", help="Path to agent-compose.yml file"),
    all: bool = typer.Option(False, "-a", "--all", help="Show all containers"),
):
    """List running agents."""
    compose_file = spec_file.parent / "docker-compose.yml"
    
    if not compose_file.exists():
        console.print("[red]Error:[/red] No system configuration found")
        raise typer.Exit(1)
    
    runner = DockerComposeRunner(compose_file)
    result = runner.ps(all=all)
    raise typer.Exit(result.returncode)


def main():
    """Entry point for the CLI."""
    app()


# Register test command
app.command(name="test")(test_workflow)


if __name__ == "__main__":
    main()

