#!/usr/bin/env python3
"""Test script to validate Grok-4 Fast API models"""

import os
import asyncio
import time
from xai_sdk import AsyncClient
from xai_sdk.chat import user, system
from dotenv import load_dotenv
from pydantic import BaseModel

# Load environment variables
load_dotenv()

class SimpleResponse(BaseModel):
    text: str

async def test_grok_model(model_name: str, test_name: str):
    """Test a specific Grok model with timing"""
    api_key = os.environ.get("XAI_API_KEY")
    if not api_key:
        print(f"❌ {test_name}: No API key found")
        return False

    client = AsyncClient(api_key=api_key)

    print(f"\n🧪 Testing {test_name} ({model_name})...")
    start_time = time.time()

    try:
        chat = client.chat.create(
            model=model_name,
            messages=[
                system("You are a helpful assistant."),
                user("Reply with just the word 'SUCCESS' if you can respond.")
            ],
            max_tokens=20,
            temperature=0.1
        )

        response, parsed = await chat.parse(shape=SimpleResponse)
        elapsed = time.time() - start_time

        print(f"✅ {test_name}: Success in {elapsed:.2f}s")
        print(f"   Response: {parsed.text}")
        return True

    except Exception as e:
        elapsed = time.time() - start_time
        print(f"❌ {test_name}: Error after {elapsed:.2f}s")
        print(f"   Error: {type(e).__name__}: {e}")
        return False

async def test_concurrent_calls(model_name: str, num_calls: int = 3):
    """Test concurrent calls to see if that's causing issues"""
    print(f"\n🔄 Testing {num_calls} concurrent calls to {model_name}...")

    api_key = os.environ.get("XAI_API_KEY")
    client = AsyncClient(api_key=api_key)

    async def single_call(call_id: int):
        start_time = time.time()
        try:
            chat = client.chat.create(
                model=model_name,
                messages=[user(f"Reply with 'Call {call_id} success'")],
                max_tokens=10,
                temperature=0.1
            )
            response, parsed = await chat.parse(shape=SimpleResponse)
            elapsed = time.time() - start_time
            print(f"   Call {call_id}: ✅ {elapsed:.2f}s - {parsed.text}")
            return True
        except Exception as e:
            elapsed = time.time() - start_time
            print(f"   Call {call_id}: ❌ {elapsed:.2f}s - {type(e).__name__}: {e}")
            return False

    start_time = time.time()
    tasks = [single_call(i+1) for i in range(num_calls)]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    total_elapsed = time.time() - start_time

    success_count = sum(1 for r in results if r is True)
    print(f"📊 Concurrent test: {success_count}/{num_calls} succeeded in {total_elapsed:.2f}s")
    return success_count == num_calls

async def test_simple_vs_reasoning():
    """Test if reasoning model is significantly slower"""
    print(f"\n⚡ Speed comparison test...")

    # Test Grok-3 (baseline)
    await test_grok_model("grok-3", "Grok-3 (baseline)")

    # Test Grok-4 Fast models
    await test_grok_model("grok-4-fast-non-reasoning", "Grok-4 Fast Non-Reasoning")
    await test_grok_model("grok-4-fast-reasoning", "Grok-4 Fast Reasoning")

async def test_complex_reasoning():
    """Test with a more complex prompt similar to ARC challenges"""
    print(f"\n🧩 Testing with ARC-like reasoning prompt...")

    api_key = os.environ.get("XAI_API_KEY")
    client = AsyncClient(api_key=api_key)

    complex_prompt = """
    You are solving an ARC (Abstraction and Reasoning Corpus) puzzle.

    Given this pattern:
    Input: [[1, 0, 1], [0, 1, 0], [1, 0, 1]]
    Output: [[2, 0, 2], [0, 2, 0], [2, 0, 2]]

    What transformation rule converts 1s to 2s while keeping 0s unchanged?
    Reply with just: "Replace 1 with 2"
    """

    start_time = time.time()
    try:
        chat = client.chat.create(
            model="grok-4-fast-reasoning",
            messages=[user(complex_prompt)],
            max_tokens=50,
            temperature=0.1
        )

        response, parsed = await chat.parse(shape=SimpleResponse)
        elapsed = time.time() - start_time

        print(f"✅ Complex reasoning: Success in {elapsed:.2f}s")
        print(f"   Response: {parsed.text}")
        return True

    except Exception as e:
        elapsed = time.time() - start_time
        print(f"❌ Complex reasoning: Error after {elapsed:.2f}s")
        print(f"   Error: {type(e).__name__}: {e}")
        return False

async def main():
    print("🚀 Grok-4 Fast API Validation Test")
    print("=" * 50)

    # Test individual models
    await test_simple_vs_reasoning()

    # Test concurrent calls (like the solver does)
    await test_concurrent_calls("grok-4-fast-reasoning", 3)

    # Test complex reasoning
    await test_complex_reasoning()

    print("\n" + "=" * 50)
    print("🏁 Test completed!")

if __name__ == "__main__":
    asyncio.run(main())