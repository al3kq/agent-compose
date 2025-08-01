#!/usr/bin/env python3
"""Direct test of agent-compose functionality."""

import sys
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

from cli.generator import AgentComposeGenerator
from cli.validate import format_validation_error
from jsonschema import ValidationError


def main():
    """Test agent-compose functionality directly."""
    example_path = Path("examples/research-writer/agent-compose.yml")
    
    print("=== Testing Agent Compose MVP (Direct) ===")
    
    # Test 1: Validate
    print("\n1. Validating agent-compose.yml...")
    generator = AgentComposeGenerator()
    
    try:
        spec = generator.load_spec(example_path)
        print(f"✅ {example_path} is valid")
        print(f"   Version: {spec.get('version')}")
        print(f"   Agents: {', '.join(spec.get('agents', {}).keys())}")
    except ValidationError as e:
        print(f"❌ Validation failed:")
        print(format_validation_error(e))
        return 1
    
    # Test 2: Generate
    print("\n2. Generating docker-compose.yml...")
    output_path = example_path.parent / "docker-compose.yml"
    
    try:
        with open(output_path, 'w') as f:
            generator.generate(example_path, output=f)
        print(f"✅ Generated {output_path}")
        print(f"   Size: {output_path.stat().st_size} bytes")
    except Exception as e:
        print(f"❌ Generation failed: {e}")
        return 1
    
    # Test 3: Show sample of generated content
    print("\n3. Generated docker-compose.yml preview:")
    with open(output_path) as f:
        lines = f.readlines()
        print("   " + "   ".join(lines[:10]))  # Show first 10 lines
        print("   ...")
    
    # Test 4: Check agent configs
    configs_dir = example_path.parent / "configs"
    if configs_dir.exists():
        print(f"\n4. Agent configuration files:")
        for config_file in configs_dir.glob("*.yaml"):
            print(f"   ✅ {config_file.name}")
    
    print("\n✅ All tests passed!")
    print("\nThe MVP is working! Next steps:")
    print("  1. Build runtime images: docker build -t agent-compose/runtime-generic:0.1.0 runtimes/generic/")
    print("  2. Run: docker compose -f examples/research-writer/docker-compose.yml up")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())