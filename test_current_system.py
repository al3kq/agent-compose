#!/usr/bin/env python3
"""
Simple test to verify the current agent-compose system is working.
Run this after: docker compose up -d
"""

import subprocess
import sys
import time
from pathlib import Path

def run_command(cmd, description):
    """Run a command and show the result."""
    print(f"\n🔧 {description}")
    print(f"   Command: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            print(f"   ✅ Success")
            if result.stdout.strip():
                print(f"   Output: {result.stdout.strip()}")
        else:
            print(f"   ❌ Failed (exit code {result.returncode})")
            if result.stderr.strip():
                print(f"   Error: {result.stderr.strip()}")
        
        return result.returncode == 0
        
    except subprocess.TimeoutExpired:
        print(f"   ⏰ Timeout after 10 seconds")
        return False
    except Exception as e:
        print(f"   💥 Exception: {e}")
        return False

def main():
    """Test the current system."""
    print("🧪 Testing Current Agent-Compose System")
    print("=" * 50)
    
    # Check if we're in the right directory
    if not Path("examples/research-writer/agent-compose.yml").exists():
        print("❌ Please run this from the agent-compose root directory")
        sys.exit(1)
    
    print("📍 Testing from: examples/research-writer/")
    
    # Test 1: Docker containers running
    print("\n1️⃣  Checking Docker containers...")
    success = run_command(
        ["docker", "compose", "-f", "examples/research-writer/docker-compose.yml", "ps"],
        "Checking container status"
    )
    
    if not success:
        print("\n❌ Docker containers not running!")
        print("💡 Run: cd examples/research-writer && docker compose up -d")
        sys.exit(1)
    
    # Test 2: Agent health checks
    print("\n2️⃣  Testing agent health...")
    
    researcher_health = run_command(
        ["docker", "compose", "-f", "examples/research-writer/docker-compose.yml", 
         "exec", "-T", "researcher", "curl", "-s", "http://localhost:8080/health"],
        "Researcher health check"
    )
    
    writer_health = run_command(
        ["docker", "compose", "-f", "examples/research-writer/docker-compose.yml",
         "exec", "-T", "writer", "curl", "-s", "http://localhost:8080/health"],
        "Writer health check"
    )
    
    if not (researcher_health and writer_health):
        print("\n❌ Agent health checks failed!")
        print("💡 Check logs: docker compose logs researcher writer")
        sys.exit(1)
    
    # Test 3: Redis connectivity
    print("\n3️⃣  Testing Redis connectivity...")
    redis_ping = run_command(
        ["docker", "compose", "-f", "examples/research-writer/docker-compose.yml",
         "exec", "-T", "redis", "redis-cli", "ping"],
        "Redis ping test"
    )
    
    if not redis_ping:
        print("\n❌ Redis connectivity failed!")
        sys.exit(1)
    
    # Test 4: Send test message
    print("\n4️⃣  Testing agent workflow...")
    
    # Send test message
    test_message = '{"content": "Test: Say hello in 5 words", "timestamp": ' + str(time.time()) + '}'
    message_sent = run_command(
        ["docker", "compose", "-f", "examples/research-writer/docker-compose.yml",
         "exec", "-T", "redis", "redis-cli", "publish", "research_requests", test_message],
        "Sending test message to researcher"
    )
    
    if message_sent:
        print("\n⏳ Waiting 10 seconds for agent to process...")
        time.sleep(10)
        
        # Check recent logs
        print("\n📋 Recent researcher logs:")
        run_command(
            ["docker", "compose", "-f", "examples/research-writer/docker-compose.yml",
             "logs", "--tail=5", "researcher"],
            "Checking researcher logs"
        )
    
    # Test 5: Docker test runner
    print("\n5️⃣  Testing Docker-native test runner...")
    
    docker_test = run_command(
        ["docker", "compose", "-f", "examples/research-writer/docker-compose.yml",
         "exec", "-T", "researcher", "python", "-c", '''
import asyncio
import redis.asyncio as redis

async def quick_test():
    try:
        client = await redis.from_url("redis://redis:6379")
        await client.ping()
        result = await client.publish("research_requests", \'{"content":"Quick ping","timestamp":1}\')
        print(f"✅ Redis test: {result} subscribers")
        await client.close()
        return True
    except Exception as e:
        print(f"❌ Redis test failed: {e}")
        return False

success = asyncio.run(quick_test())
exit(0 if success else 1)
         '''],
        "Docker-native Redis test"
    )
    
    # Results
    print("\n" + "=" * 50)
    print("📊 Test Results Summary:")
    
    if all([researcher_health, writer_health, redis_ping, message_sent, docker_test]):
        print("🎉 ALL TESTS PASSED!")
        print("\n✅ Your agent-compose system is working correctly!")
        print("\n🚀 Next steps:")
        print("   • Run: cd examples/research-writer && python docker_test.py")
        print("   • Try: agent-compose test examples/research-writer/agent-compose.yml")
        print("   • Create your own agent workflows!")
    else:
        print("❌ Some tests failed. Check the output above.")
        print("\n🔧 Troubleshooting:")
        print("   • Ensure Docker is running")
        print("   • Run: docker compose up -d")
        print("   • Check: docker compose logs")

if __name__ == "__main__":
    main()