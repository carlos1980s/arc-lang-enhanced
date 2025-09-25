#!/usr/bin/env python3
"""Simple test to verify XAI API is working"""

import os
import asyncio
import time
from xai_sdk import AsyncClient
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

async def test_simple_grok_call():
    """Test a simple call to Grok"""
    api_key = os.environ.get("XAI_API_KEY")
    if not api_key:
        print("ERROR: XAI_API_KEY not found in environment")
        return

    print(f"API Key found: {api_key[:10]}...")

    client = AsyncClient(api_key=api_key)

    print("Making simple test call to Grok-beta...")
    start_time = time.time()

    try:
        response = await client.chat.create(
            model="grok-beta",
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": "Reply with just the word 'working' if you receive this."}
            ],
            max_tokens=10,
            temperature=0.1
        )

        elapsed = time.time() - start_time
        print(f"✓ Success! Response received in {elapsed:.2f} seconds")
        print(f"Response: {response.choices[0].message.content}")

    except Exception as e:
        elapsed = time.time() - start_time
        print(f"✗ Error after {elapsed:.2f} seconds: {type(e).__name__}: {e}")

    await client.close()

async def test_grok_4():
    """Test Grok-4 model specifically"""
    api_key = os.environ.get("XAI_API_KEY")
    if not api_key:
        return

    client = AsyncClient(api_key=api_key)

    print("\nTesting Grok-4 model...")
    start_time = time.time()

    try:
        response = await client.chat.create(
            model="grok-4",
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": "What is 2+2? Reply with just the number."}
            ],
            max_tokens=10,
            temperature=0.1
        )

        elapsed = time.time() - start_time
        print(f"✓ Grok-4 Success! Response received in {elapsed:.2f} seconds")
        print(f"Response: {response.choices[0].message.content}")

    except Exception as e:
        elapsed = time.time() - start_time
        print(f"✗ Grok-4 Error after {elapsed:.2f} seconds: {type(e).__name__}: {e}")

    await client.close()

async def main():
    print("=== XAI API Test ===\n")
    await test_simple_grok_call()
    await test_grok_4()
    print("\n=== Test Complete ===")

if __name__ == "__main__":
    asyncio.run(main())