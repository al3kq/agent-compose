"""Generic agent runtime entrypoint."""

import asyncio
import json
import os
import signal
import sys
from typing import Any, Dict, Optional

import aiohttp
import redis.asyncio as redis
import yaml


class GenericAgent:
    """A generic agent runtime that connects to Redis for inter-agent communication."""
    
    def __init__(self):
        self.name = os.environ.get('AGENT_NAME', 'agent')
        self.bus_url = os.environ.get('AGENT_BUS_URL', 'redis://redis:6379/0')
        self.model = os.environ.get('MODEL', 'gpt-3.5-turbo')
        self.goal = os.environ.get('AGENT_GOAL', 'Process messages')
        self.channel_in = os.environ.get('CHANNEL_IN')
        self.channel_out = os.environ.get('CHANNEL_OUT')
        
        self.redis_client: Optional[redis.Redis] = None
        self.running = True
        self.config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load agent configuration from mounted file."""
        config_path = '/agent/config.yaml'
        if os.path.exists(config_path):
            with open(config_path) as f:
                return yaml.safe_load(f)
        return {}
    
    async def start(self):
        """Start the agent."""
        print(f"Starting agent '{self.name}' with model '{self.model}'")
        print(f"Goal: {self.goal}")
        
        # Connect to Redis
        self.redis_client = await redis.from_url(self.bus_url)
        
        # Start health check server
        asyncio.create_task(self._health_server())
        
        # Start message processing
        if self.channel_in:
            await self._process_messages()
        else:
            print("No input channel configured, running in idle mode")
            while self.running:
                await asyncio.sleep(1)
    
    async def _process_messages(self):
        """Process messages from input channel."""
        print(f"Listening on channel: {self.channel_in}")
        
        pubsub = self.redis_client.pubsub()
        await pubsub.subscribe(self.channel_in)
        
        async for message in pubsub.listen():
            if message['type'] == 'message':
                try:
                    data = json.loads(message['data'])
                    result = await self._handle_message(data)
                    
                    # Publish result if output channel is configured
                    if self.channel_out and result:
                        await self.redis_client.publish(
                            self.channel_out,
                            json.dumps(result)
                        )
                except Exception as e:
                    print(f"Error processing message: {e}")
    
    async def _handle_message(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """Handle a single message. Override in subclasses for custom logic."""
        print(f"Received message: {message}")
        
        # Simulate processing with the configured model
        return {
            'agent': self.name,
            'model': self.model,
            'processed': message,
            'status': 'completed'
        }
    
    async def _health_server(self):
        """Run a simple HTTP health check server."""
        async def health_handler(request):
            return aiohttp.web.Response(
                text=json.dumps({
                    'status': 'healthy',
                    'agent': self.name,
                    'model': self.model
                }),
                content_type='application/json'
            )
        
        app = aiohttp.web.Application()
        app.router.add_get('/health', health_handler)
        
        runner = aiohttp.web.AppRunner(app)
        await runner.setup()
        site = aiohttp.web.TCPSite(runner, '0.0.0.0', 8080)
        await site.start()
    
    def stop(self):
        """Stop the agent."""
        print(f"Stopping agent '{self.name}'")
        self.running = False


async def main():
    """Main entry point."""
    agent = GenericAgent()
    
    # Handle shutdown signals
    def signal_handler(sig, frame):
        agent.stop()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        await agent.start()
    except Exception as e:
        print(f"Agent error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())