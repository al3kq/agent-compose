#!/usr/bin/env python3
"""Test runner script for agent-compose."""

import subprocess
import sys
from pathlib import Path


def run_tests():
    """Run the test suite with various configurations."""
    
    print("🧪 Running Agent Compose Test Suite")
    print("=" * 50)
    
    # Check if pytest is available
    try:
        import pytest
    except ImportError:
        print("❌ pytest not found. Install with: pip install pytest")
        return 1
    
    # Add current directory to Python path
    project_root = Path(__file__).parent
    sys.path.insert(0, str(project_root))
    
    test_configs = [
        {
            "name": "Unit Tests",
            "args": ["tests/test_validation.py", "tests/test_converter.py", "tests/test_generator.py", "tests/test_docker_runner.py"],
            "description": "Core functionality tests"
        },
        {
            "name": "CLI Tests", 
            "args": ["tests/test_cli.py"],
            "description": "Command-line interface tests"
        },
        {
            "name": "Integration Tests",
            "args": ["tests/test_integration.py"],
            "description": "End-to-end workflow tests"
        }
    ]
    
    overall_success = True
    
    for config in test_configs:
        print(f"\n🔍 {config['name']}")
        print(f"   {config['description']}")
        print("-" * 30)
        
        cmd = ["python", "-m", "pytest"] + config["args"] + ["-v"]
        
        try:
            result = subprocess.run(cmd, cwd=project_root)
            if result.returncode != 0:
                print(f"❌ {config['name']} failed")
                overall_success = False
            else:
                print(f"✅ {config['name']} passed")
        except Exception as e:
            print(f"❌ Error running {config['name']}: {e}")
            overall_success = False
    
    print("\n" + "=" * 50)
    if overall_success:
        print("🎉 All tests passed!")
        return 0
    else:
        print("💥 Some tests failed")
        return 1


def run_coverage():
    """Run tests with coverage reporting."""
    print("📊 Running tests with coverage...")
    
    try:
        import coverage
    except ImportError:
        print("❌ coverage not found. Install with: pip install coverage")
        return 1
    
    cmd = [
        "python", "-m", "coverage", "run", "--source=.", "-m", "pytest", "tests/",
        "--tb=short"
    ]
    
    result = subprocess.run(cmd)
    if result.returncode == 0:
        # Show coverage report
        subprocess.run(["python", "-m", "coverage", "report"])
        subprocess.run(["python", "-m", "coverage", "html"])
        print("📈 Coverage report generated in htmlcov/")
    
    return result.returncode


def main():
    """Main entry point."""
    if len(sys.argv) > 1:
        if sys.argv[1] == "--coverage":
            return run_coverage()
        elif sys.argv[1] == "--help":
            print("Usage:")
            print("  python run_tests.py           # Run all tests")
            print("  python run_tests.py --coverage # Run with coverage")
            print("  python run_tests.py --help     # Show this help")
            return 0
    
    return run_tests()


if __name__ == "__main__":
    sys.exit(main())