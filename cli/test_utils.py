"""
Utilities for running agent-compose tests from host machine.
"""

import subprocess
import tempfile
import json
from pathlib import Path
from typing import Dict, Any, Optional
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()

class DockerTestRunner:
    """Run tests inside Docker containers to access the agent network."""
    
    def __init__(self, project_path: Path):
        self.project_path = project_path
    
    def create_test_container_script(self, test_config: Dict[str, Any]) -> str:
        """Create a Python script to run inside a container."""
        return f'''
import asyncio
import json
import time
import redis.asyncio as redis

async def run_test():
    """Run the configured test."""
    print("🧪 Running test: {test_config.get('name', 'Unnamed Test')}")
    print(f"📝 {test_config.get('description', '')}")
    
    # Connect to Redis
    try:
        redis_client = await redis.from_url('redis://redis:6379')
        await redis_client.ping()
        print("✅ Connected to Redis")
    except Exception as e:
        print(f"❌ Redis connection failed: {{e}}")
        return False
    
    try:
        # Set up monitoring
        channels = {test_config.get('expect_responses', [])}
        if channels:
            pubsub = redis_client.pubsub()
            await pubsub.subscribe(*channels)
            print(f"🎧 Monitoring channels: {{', '.join(channels)}}")
        
        # Send test messages
        messages_sent = 0
        for msg in {test_config.get('messages', [])}:
            channel = msg['channel']
            content = msg['content']
            
            message = {{
                "content": content,
                "timestamp": time.time(),
                "test_id": f"test_{{int(time.time())}}"
            }}
            
            print(f"📤 Sending to {{channel}}: {{content[:50]}}...")
            result = await redis_client.publish(channel, json.dumps(message))
            
            if result > 0:
                messages_sent += 1
                print(f"✅ Sent to {{result}} subscriber(s)")
            else:
                print(f"⚠️  No subscribers on {{channel}}")
        
        if messages_sent == 0:
            print("❌ No messages were sent successfully")
            return False
        
        # Listen for responses
        success = True  # Initialize success variable
        if channels:
            responses = []
            timeout = {test_config.get('timeout', 60)}
            start_time = time.time()
            
            async for message in pubsub.listen():
                if message['type'] == 'message':
                    channel = message['channel'].decode()
                    data = json.loads(message['data'])
                    
                    print(f"📨 Response from {{channel}}: {{data.get('status', 'unknown')}}")
                    responses.append({{'channel': channel, 'data': data}})
                    
                    # Check if we have enough responses
                    if len(responses) >= len(channels):
                        break
                
                if (time.time() - start_time) > timeout:
                    print(f"⏰ Timeout after {{timeout}}s")
                    break
            
            # Evaluate success
            success_criteria = {test_config.get('success_criteria', [])}
            success = len(responses) > 0
            
            for criteria in success_criteria:
                if 'response_count' in criteria:
                    if len(responses) < criteria['response_count']:
                        success = False
                        print(f"❌ Expected {{criteria['response_count']}} responses, got {{len(responses)}}")
                
                if 'status' in criteria:
                    if not any(r['data'].get('status') == criteria['status'] for r in responses):
                        success = False
                        print(f"❌ No response with status '{{criteria['status']}}'")
            
            print(f"\\n📊 Results: {{len(responses)}} responses, {{'✅ PASS' if success else '❌ FAIL'}}")
            return success
        
        return True
    
    finally:
        await redis_client.close()

if __name__ == "__main__":
    try:
        success = asyncio.run(run_test())
    except Exception as e:
        print(f"❌ Test execution failed: {{e}}")
        success = False
    exit(0 if success else 1)
'''
    
    def run_test_in_container(self, test_config: Dict[str, Any], compose_file: Optional[Path] = None) -> bool:
        """Run a test by executing it inside a Docker container."""
        
        # Create temporary test script
        script_content = self.create_test_container_script(test_config)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(script_content)
            temp_script = f.name
        
        try:
            # Run the test script inside a container connected to the agent network
            compose_args = []
            if compose_file:
                compose_args = ['-f', str(compose_file.absolute())]
            
            # Find an available service to use as the test container
            test_service = self._find_test_service(compose_file)
            if not test_service:
                console.print("❌ No suitable service found for testing", style="red")
                return False
            
            # Get the network name from the compose file
            network_name = self._get_network_name(compose_file)
            if not network_name:
                console.print("❌ Could not determine network name", style="red")
                return False
            
            cmd = [
                'docker', 'compose', *compose_args,
                'run', '--rm', '--no-deps',
                '-v', f'{temp_script}:/test_script.py',
                test_service,  # Use dynamically found service
                'python', '-u', '/test_script.py'
            ]
            
            console.print(f"🐳 Running test in Docker container...")
            
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console
            ) as progress:
                task = progress.add_task("Executing test...", total=None)
                
                result = subprocess.run(
                    cmd,
                    cwd=self.project_path,
                    capture_output=True,
                    text=True
                )
            
            # Show output
            if result.stdout:
                console.print(result.stdout)
            
            if result.stderr and result.returncode != 0:
                console.print(f"❌ Error: {result.stderr}", style="red")
            
            return result.returncode == 0
            
        finally:
            # Clean up temp file
            import os
            try:
                os.unlink(temp_script)
            except:
                pass
    
    def _find_test_service(self, compose_file: Optional[Path]) -> Optional[str]:
        """Find a suitable service to use for testing."""
        if not compose_file or not compose_file.exists():
            return None
        
        import yaml
        try:
            with open(compose_file) as f:
                compose_config = yaml.safe_load(f)
            
            services = compose_config.get('services', {})
            
            # Look for agent services (not redis, egress-proxy, etc.)
            agent_services = []
            for service_name, service_config in services.items():
                # Skip infrastructure services
                if service_name in ['redis', 'egress-proxy']:
                    continue
                
                # Check if it's an agent service (has the runtime image)
                image = service_config.get('image', '')
                if 'agent-compose/runtime-generic' in image:
                    agent_services.append(service_name)
            
            # Return the first available agent service
            return agent_services[0] if agent_services else None
            
        except Exception as e:
            console.print(f"❌ Error reading compose file: {e}", style="red")
            return None
    
    def _get_network_name(self, compose_file: Optional[Path]) -> Optional[str]:
        """Get the network name from the compose file."""
        if not compose_file or not compose_file.exists():
            return None
        
        import yaml
        try:
            with open(compose_file) as f:
                compose_config = yaml.safe_load(f)
            
            # Get the project name from the directory name
            project_name = compose_file.parent.name
            
            # Look for the agent-bus network
            networks = compose_config.get('networks', {})
            for network_name in networks.keys():
                if 'agent-bus' in network_name:
                    # Return the full network name (project_network)
                    return f"{project_name}_{network_name}"
            
            # Fallback to default naming
            return f"{project_name}_agent-bus"
            
        except Exception as e:
            console.print(f"❌ Error reading compose file: {e}", style="red")
            return None


def run_docker_test(project_path: Path, test_name: str = "health_check") -> bool:
    """Run a test using Docker containers."""
    
    # Load test configuration
    test_config_file = project_path / "agent-compose.test.yml"
    if not test_config_file.exists():
        console.print(f"❌ No test configuration found: {test_config_file}", style="red")
        return False
    
    import yaml
    with open(test_config_file) as f:
        test_suite = yaml.safe_load(f)
    
    # Find the specific test
    test_config = None
    for test in test_suite.get('test_suite', {}).get('tests', []):
        if test.get('name') == test_name:
            test_config = test
            break
    
    if not test_config:
        console.print(f"❌ Test '{test_name}' not found in configuration", style="red")
        available = [t.get('name') for t in test_suite.get('test_suite', {}).get('tests', [])]
        console.print(f"Available tests: {', '.join(available)}")
        return False
    
    # Run the test
    runner = DockerTestRunner(project_path)
    compose_file = project_path / "docker-compose.yml"
    
    return runner.run_test_in_container(test_config, compose_file)