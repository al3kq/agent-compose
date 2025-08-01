"""Generic agent runtime entrypoint."""

import asyncio
import json
import os
import signal
import sys
from typing import Any, Dict, Optional

from aiohttp import web
import aiohttp
import redis.asyncio as redis
import yaml
from openai import AsyncOpenAI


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
        
        # OpenAI client
        openai_api_key = os.getenv('OPENAI_API_KEY')
        if not openai_api_key:
            print("⚠️  WARNING: No OPENAI_API_KEY found. Agent will run in simulation mode.")
            self.openai_client = None
        else:
            self.openai_client = AsyncOpenAI(api_key=openai_api_key)
            print(f"✅ OpenAI client initialized for model: {self.model}")
    
    def _load_config(self) -> Dict[str, Any]:
        """Load agent configuration from mounted file."""
        config_path = '/agent/config.yaml'
        if os.path.exists(config_path):
            with open(config_path) as f:
                return yaml.safe_load(f)
        return {}
    
    async def start(self):
        """Start the agent."""
        print(f"\n🚀 Starting agent '{self.name}'")
        print(f"   Model: {self.model}")
        print(f"   Goal: {self.goal}")
        print(f"   Input Channel: {self.channel_in or 'None'}")
        print(f"   Output Channel: {self.channel_out or 'None'}")
        print(f"   OpenAI Status: {'✅ Connected' if self.openai_client else '⚠️  Simulation Mode'}")
        
        # Connect to Redis
        try:
            self.redis_client = await redis.from_url(self.bus_url)
            print(f"   Redis: ✅ Connected to {self.bus_url}")
        except Exception as e:
            print(f"   Redis: ❌ Failed to connect: {e}")
            raise
        
        # Start health check server
        asyncio.create_task(self._health_server())
        print(f"   Health Server: ✅ Running on :8080/health")
        
        # Start message processing
        if self.channel_in:
            print(f"   🎧 Listening for messages on channel: {self.channel_in}")
            await self._process_messages()
        else:
            print("   💤 No input channel configured, running in idle mode")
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
        """Handle a single message with OpenAI processing."""
        print(f"🔄 [{self.name}] Processing message: {message}")
        
        if self.openai_client is None:
            print(f"⚠️  [{self.name}] No OpenAI client - running in simulation mode")
            return {
                'agent': self.name,
                'model': self.model,
                'processed': message,
                'status': 'simulated',
                'response': f"[SIMULATION] {self.name} would process: {message.get('content', message)}"
            }
        
        try:
            # Extract the actual request from the message
            user_content = message.get('content', str(message))
            
            # Create system prompt based on agent's goal
            system_prompt = f"You are {self.name}, an AI agent. Your goal is: {self.goal}"
            if hasattr(self, 'config') and self.config.get('permissions', {}).get('tools'):
                tools = self.config['permissions']['tools']
                system_prompt += f" You have access to these tools: {', '.join(tools)}"
            
            print(f"🤖 [{self.name}] Calling {self.model} with request: {user_content}")
            
            # Call OpenAI
            response = await self.openai_client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content}
                ],
                max_tokens=1000,
                temperature=0.7
            )
            
            ai_response = response.choices[0].message.content
            print(f"✅ [{self.name}] OpenAI response: {ai_response[:100]}...")
            
            return {
                'agent': self.name,
                'model': self.model,
                'request': user_content,
                'response': ai_response,
                'status': 'completed',
                'timestamp': asyncio.get_event_loop().time()
            }
            
        except Exception as e:
            print(f"❌ [{self.name}] Error calling OpenAI: {e}")
            return {
                'agent': self.name,
                'model': self.model,
                'request': message.get('content', str(message)),
                'error': str(e),
                'status': 'error',
                'timestamp': asyncio.get_event_loop().time()
            }
    
    async def _health_server(self):
        """Run a simple HTTP health check server."""
        async def health_handler(request):
            return web.Response(
                text=json.dumps({
                    'status': 'healthy',
                    'agent': self.name,
                    'model': self.model
                }),
                content_type='application/json'
            )
        
        app = web.Application()
        app.router.add_get('/health', health_handler)
        
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, '0.0.0.0', 8080)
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