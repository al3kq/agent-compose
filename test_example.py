#!/usr/bin/env python3
"""Quick test script to demonstrate agent-compose functionality."""

import subprocess
import sys
from pathlib import Path


def run_command(cmd):
    """Run a command and print output."""
    print(f"\n$ {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.stdout:
        print(result.stdout)
    if result.stderr:
        print(result.stderr, file=sys.stderr)
    return result.returncode


def main():
    """Test agent-compose commands."""
    example_path = Path("examples/research-writer/agent-compose.yml")
    
    print("=== Testing Agent Compose MVP ===")
    
    # Test 1: Validate
    print("\n1. Validating agent-compose.yml...")
    if run_command(["agent-compose", "validate", str(example_path)]) != 0:
        print("❌ Validation failed")
        return 1
    
    # Test 2: Generate
    print("\n2. Generating docker-compose.yml...")
    output_path = example_path.parent / "docker-compose.yml"
    if run_command(["agent-compose", "generate", str(example_path), "-o", str(output_path)]) != 0:
        print("❌ Generation failed")
        return 1
    
    # Test 3: Check generated file
    print("\n3. Checking generated file...")
    if output_path.exists():
        print(f"✅ Generated {output_path}")
        print(f"   Size: {output_path.stat().st_size} bytes")
    else:
        print("❌ Generated file not found")
        return 1
    
    # Test 4: Validate docker-compose syntax
    print("\n4. Validating docker-compose syntax...")
    result = subprocess.run(
        ["docker", "compose", "-f", str(output_path), "config", "-q"],
        capture_output=True
    )
    if result.returncode == 0:
        print("✅ Valid docker-compose.yml")
    else:
        print("❌ Invalid docker-compose.yml")
        return 1
    
    print("\n✅ All tests passed!")
    print("\nNext steps:")
    print("  1. Build runtime images: docker build -t agent-compose/runtime-generic:0.1.0 runtimes/generic/")
    print("  2. Run the system: agent-compose up examples/research-writer/agent-compose.yml")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())