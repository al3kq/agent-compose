"""
CLI command for testing agent-compose workflows.
"""

import asyncio
from pathlib import Path
from typing import Optional
import typer
from rich.console import Console

from .test_runner import run_test_from_config
from .test_utils import run_docker_test

console = Console()

def test_workflow(
    spec_file: str = typer.Argument("agent-compose.yml", help="Path to agent-compose.yml file"),
    test_type: str = typer.Option("health_check", "--type", "-t", help="Type of test to run (health_check, simple_workflow, complex_workflow)"),
    redis_url: str = typer.Option("redis://localhost:6379", "--redis", help="Redis connection URL"),
    docker: bool = typer.Option(True, "--docker/--host", help="Run test in Docker container (recommended)"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Verbose output")
):
    """
    Test an agent-compose workflow.
    
    This command runs integration tests on your agent workflows to verify
    they're working correctly.
    """
    
    spec_path = Path(spec_file)
    if not spec_path.exists():
        console.print(f"❌ Specification file not found: {spec_file}", style="red")
        raise typer.Exit(1)
    
    console.print(f"🧪 Testing workflow: {spec_file}", style="bold blue")
    
    try:
        success = False  # Initialize success variable
        
        if docker:
            # Use Docker-based testing (recommended)
            console.print("🐳 Using Docker container for testing (can access agent network)")
            success = run_docker_test(spec_path.parent, test_type)
        else:
            # Use host-based testing (requires Redis port exposure)
            console.print("🖥️  Using host-based testing (requires Redis port 6379 exposed)")
            success = asyncio.run(run_test_from_config(spec_path, test_type))
        
        if success:
            console.print("\n🎉 All tests passed!", style="bold green")
            raise typer.Exit(0)
        else:
            console.print("\n❌ Some tests failed!", style="bold red")
            raise typer.Exit(1)
            
    except KeyboardInterrupt:
        console.print("\n⏹️  Test interrupted by user", style="yellow")
        raise typer.Exit(130)
    except typer.Exit:
        # Re-raise typer.Exit exceptions (these are normal control flow)
        raise
    except Exception as e:
        console.print(f"\n💥 Test error: {e}", style="red")
        if verbose:
            import traceback
            console.print(traceback.format_exc())
        raise typer.Exit(1)