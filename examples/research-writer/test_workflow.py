#!/usr/bin/env python3
"""
Test script to trigger agent workflows in the research-writer example.
This sends a research request and shows the complete multi-agent workflow.
"""

import asyncio
import json
import redis.asyncio as redis
import time

async def main():
    print("🧪 Testing Research-Writer Agent Workflow\n")
    
    # Connect to Redis (inside Docker network)
    try:
        # Try Docker network first, fallback to localhost if Redis is exposed
        try:
            redis_client = await redis.from_url('redis://localhost:6379')
            await redis_client.ping()
        except:
            # If running inside Docker or port not exposed, this won't work
            raise Exception("Redis not accessible from host. Run this test from inside Docker network.")
        print("✅ Connected to Redis")
    except Exception as e:
        print(f"❌ Failed to connect to Redis: {e}")
        print("Make sure the agent system is running: docker compose up -d")
        return
    
    # Set up message monitoring
    pubsub = redis_client.pubsub()
    await pubsub.subscribe('research_results', 'final_articles')
    
    print("🎧 Listening for agent responses...")
    
    # Send a research request
    research_topic = "artificial intelligence and automation in healthcare"
    request_message = {
        "content": f"Please research the topic: {research_topic}. Provide key insights, current trends, and potential impact.",
        "timestamp": time.time(),
        "request_id": f"test_req_{int(time.time())}"
    }
    
    print(f"📤 Sending research request: {research_topic}")
    await redis_client.publish('research_requests', json.dumps(request_message))
    
    # Listen for responses
    response_count = 0
    timeout = 60  # 60 seconds timeout
    start_time = time.time()
    
    async for message in pubsub.listen():
        if message['type'] == 'message':
            channel = message['channel'].decode()
            data = json.loads(message['data'])
            
            print(f"\n🔔 Response from {channel}:")
            print(f"   Agent: {data.get('agent', 'unknown')}")
            print(f"   Status: {data.get('status', 'unknown')}")
            
            if data.get('response'):
                print(f"   Response: {data['response'][:200]}...")
            elif data.get('error'):
                print(f"   Error: {data['error']}")
            
            response_count += 1
            
            # The writer automatically picks up research_results, so no manual forwarding needed
            if channel == 'research_results':
                print(f"\n✅ Research completed! Writer should now process this automatically...")
            elif channel == 'final_articles':
                print(f"\n📄 Final article completed!")
            
            # Stop after getting both responses or on timeout
            if response_count >= 2 or (time.time() - start_time) > timeout:
                break
    
    print(f"\n✅ Test completed! Received {response_count} responses.")
    print("\n📊 To see full agent logs, run:")
    print("   docker compose logs researcher")
    print("   docker compose logs writer")
    
    await redis_client.close()

if __name__ == "__main__":
    asyncio.run(main())