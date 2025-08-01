"""
Agent Compose Test Runner

Provides testing utilities and framework for agent-compose projects.
"""

import asyncio
import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Any
import redis.asyncio as redis
import yaml
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()

class AgentComposeTestRunner:
    """Test runner for agent-compose workflows."""
    
    def __init__(self, project_path: Path):
        self.project_path = project_path
        self.redis_client: Optional[redis.Redis] = None
        
    async def connect_to_redis(self, redis_url: str = "redis://localhost:6379") -> bool:
        """Connect to Redis message bus."""
        try:
            self.redis_client = await redis.from_url(redis_url)
            await self.redis_client.ping()
            return True
        except Exception as e:
            console.print(f"❌ Failed to connect to Redis: {e}", style="red")
            return False
    
    async def load_agent_spec(self, spec_file: Path) -> Dict[str, Any]:
        """Load agent-compose.yml specification."""
        with open(spec_file) as f:
            return yaml.safe_load(f)
    
    async def discover_channels(self, spec: Dict[str, Any]) -> Dict[str, List[str]]:
        """Discover all input/output channels from the spec."""
        channels = {"inputs": [], "outputs": []}
        
        for agent_name, agent_config in spec.get("agents", {}).items():
            agent_channels = agent_config.get("channels", {})
            if "in" in agent_channels:
                channels["inputs"].append(agent_channels["in"])
            if "out" in agent_channels:
                channels["outputs"].append(agent_channels["out"])
        
        return channels
    
    async def send_test_message(self, channel: str, message: Dict[str, Any]) -> bool:
        """Send a test message to a channel."""
        try:
            result = await self.redis_client.publish(channel, json.dumps(message))
            return result > 0  # Returns number of subscribers
        except Exception as e:
            console.print(f"❌ Failed to send message to {channel}: {e}", style="red")
            return False
    
    async def listen_for_responses(self, channels: List[str], timeout: int = 60) -> List[Dict[str, Any]]:
        """Listen for responses on multiple channels."""
        if not channels:
            return []
            
        responses = []
        pubsub = self.redis_client.pubsub()
        await pubsub.subscribe(*channels)
        
        console.print(f"🎧 Listening for responses on: {', '.join(channels)}")
        
        start_time = time.time()
        async for message in pubsub.listen():
            if message['type'] == 'message':
                try:
                    channel = message['channel'].decode()
                    data = json.loads(message['data'])
                    
                    responses.append({
                        'channel': channel,
                        'data': data,
                        'timestamp': time.time()
                    })
                    
                    console.print(f"📨 Response from {channel}: {data.get('status', 'unknown')}")
                    
                    # Stop if we got responses from all channels or timeout
                    unique_channels = set(r['channel'] for r in responses)
                    if len(unique_channels) >= len(channels) or (time.time() - start_time) > timeout:
                        break
                        
                except Exception as e:
                    console.print(f"⚠️  Error parsing message: {e}", style="yellow")
            
            if (time.time() - start_time) > timeout:
                console.print(f"⏰ Timeout after {timeout}s", style="yellow")
                break
        
        await pubsub.close()
        return responses
    
    async def run_workflow_test(self, test_config: Dict[str, Any]) -> Dict[str, Any]:
        """Run a complete workflow test."""
        results = {
            "success": False,
            "messages_sent": 0,
            "responses_received": 0,
            "errors": [],
            "responses": []
        }
        
        try:
            # Send test messages
            for message_config in test_config.get("messages", []):
                channel = message_config["channel"]
                content = message_config["content"]
                
                message = {
                    "content": content,
                    "timestamp": time.time(),
                    "test_id": f"test_{int(time.time())}"
                }
                
                console.print(f"📤 Sending to {channel}: {content[:50]}...")
                success = await self.send_test_message(channel, message)
                
                if success:
                    results["messages_sent"] += 1
                else:
                    results["errors"].append(f"Failed to send message to {channel}")
            
            # Listen for responses
            if results["messages_sent"] > 0:
                output_channels = test_config.get("expect_responses", [])
                timeout = test_config.get("timeout", 60)
                
                responses = await self.listen_for_responses(output_channels, timeout)
                results["responses"] = responses
                results["responses_received"] = len(responses)
                
                # Check if we got expected responses
                expected_count = len(output_channels)
                results["success"] = results["responses_received"] >= expected_count
            
        except Exception as e:
            results["errors"].append(str(e))
        
        return results

    async def close(self):
        """Close Redis connection."""
        if self.redis_client:
            await self.redis_client.close()


class TestConfiguration:
    """Helper to create test configurations."""
    
    @staticmethod
    def simple_research_test() -> Dict[str, Any]:
        """Create a simple research workflow test."""
        return {
            "name": "Research Workflow Test",
            "description": "Test the researcher → writer pipeline",
            "messages": [
                {
                    "channel": "research_requests", 
                    "content": "Research the benefits of renewable energy in 100 words"
                }
            ],
            "expect_responses": ["research_results", "final_articles"],
            "timeout": 90
        }
    
    @staticmethod
    def quick_health_test() -> Dict[str, Any]:
        """Create a quick health check test."""
        return {
            "name": "Agent Health Test",
            "description": "Quick test to verify agents are responding",
            "messages": [
                {
                    "channel": "research_requests",
                    "content": "Hello, are you working? Please respond in 5 words."
                }
            ],
            "expect_responses": ["research_results"],
            "timeout": 30
        }


async def run_test_from_config(config_file: Path, test_name: str = "default"):
    """Run a test from a configuration file."""
    # This would load test configs from a file
    # For now, use the built-in configurations
    
    if test_name == "health":
        test_config = TestConfiguration.quick_health_test()
    else:
        test_config = TestConfiguration.simple_research_test()
    
    runner = AgentComposeTestRunner(config_file.parent)
    
    try:
        # Connect to Redis
        if not await runner.connect_to_redis():
            return False
        
        console.print(f"🧪 Running test: {test_config['name']}", style="bold blue")
        console.print(f"📝 {test_config['description']}")
        
        # Run the test
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("Running workflow test...", total=None)
            results = await runner.run_workflow_test(test_config)
        
        # Display results
        table = Table(title="Test Results")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="magenta")
        
        table.add_row("Messages Sent", str(results["messages_sent"]))
        table.add_row("Responses Received", str(results["responses_received"]))
        table.add_row("Success", "✅ Yes" if results["success"] else "❌ No")
        
        if results["errors"]:
            table.add_row("Errors", "\n".join(results["errors"]))
        
        console.print(table)
        
        # Show detailed responses
        if results["responses"]:
            console.print("\n📄 Detailed Responses:", style="bold green")
            for i, response in enumerate(results["responses"], 1):
                console.print(f"\n{i}. Channel: {response['channel']}")
                console.print(f"   Status: {response['data'].get('status', 'unknown')}")
                if 'response' in response['data']:
                    response_text = response['data']['response'][:200] + "..." if len(response['data']['response']) > 200 else response['data']['response']
                    console.print(f"   Response: {response_text}")
        
        return results["success"]
        
    finally:
        await runner.close()