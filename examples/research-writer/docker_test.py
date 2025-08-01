#!/usr/bin/env python3
"""
Docker-native test runner for agent-compose workflows.
This script runs inside the Docker network and can access Redis directly.
"""

import asyncio
import json
import time
import redis.asyncio as redis

async def test_workflow():
    """Test the research-writer workflow from inside Docker network."""
    print("🧪 Docker-native Agent Workflow Test\n")
    
    # Connect to Redis using internal Docker network
    try:
        redis_client = await redis.from_url('redis://redis:6379')
        await redis_client.ping()
        print("✅ Connected to Redis (Docker network)")
    except Exception as e:
        print(f"❌ Failed to connect to Redis: {e}")
        return False
    
    try:
        # Set up monitoring for both output channels
        pubsub = redis_client.pubsub()
        await pubsub.subscribe('research_results', 'final_articles')
        print("🎧 Listening for responses...")
        
        # Send research request
        request = {
            "content": "Research AI and automation in healthcare. Provide 3 key insights in under 100 words.",
            "timestamp": time.time(),
            "test_id": f"docker_test_{int(time.time())}"
        }
        
        print("📤 Sending research request...")
        result = await redis_client.publish('research_requests', json.dumps(request))
        
        if result == 0:
            print("⚠️  No subscribers listening on research_requests")
            return False
        
        print(f"✅ Message sent to {result} subscriber(s)")
        
        # Listen for responses
        responses = []
        timeout = 90  # 90 seconds for AI processing
        start_time = time.time()
        
        async for message in pubsub.listen():
            if message['type'] == 'message':
                try:
                    channel = message['channel'].decode()
                    data = json.loads(message['data'])
                    
                    print(f"\n🔔 Response from {channel}:")
                    print(f"   Agent: {data.get('agent', 'unknown')}")
                    print(f"   Status: {data.get('status', 'unknown')}")
                    
                    if data.get('response'):
                        response_preview = data['response'][:150] + "..." if len(data['response']) > 150 else data['response']
                        print(f"   Response: {response_preview}")
                    
                    responses.append({'channel': channel, 'data': data})
                    
                    # Success criteria: got response from research_results
                    if channel == 'research_results' and data.get('status') == 'completed':
                        print(f"\n✅ Research phase completed successfully!")
                        # Wait a bit more for writer response
                        continue
                    
                    if channel == 'final_articles' and data.get('status') == 'completed':
                        print(f"\n📄 Writing phase completed successfully!")
                        break
                        
                except Exception as e:
                    print(f"⚠️  Error processing message: {e}")
            
            # Timeout check
            if (time.time() - start_time) > timeout:
                print(f"\n⏰ Test timeout after {timeout}s")
                break
        
        # Results
        print(f"\n📊 Test Results:")
        print(f"   Messages sent: 1")
        print(f"   Responses received: {len(responses)}")
        print(f"   Channels: {', '.join(set(r['channel'] for r in responses))}")
        
        success = len(responses) > 0 and any(
            r['data'].get('status') == 'completed' for r in responses
        )
        
        if success:
            print(f"\n🎉 Test PASSED - Agents are working correctly!")
        else:
            print(f"\n❌ Test FAILED - No successful responses received")
        
        return success
        
    finally:
        await redis_client.close()

if __name__ == "__main__":
    success = asyncio.run(test_workflow())
    exit(0 if success else 1)