import asyncio
import json
from pathlib import Path
import sys
sys.path.append('/Users/carlosmarinronco/arc-lang-public')

from src.models import Challenge
from src.main import output_grid_from_instructions, Model
from src.utils import random_str

# Enhanced custom instruction focusing on 2D symmetry analysis
ENHANCED_INSTRUCTION = """
Analyze the puzzle and find the symmetries in the graphs, paying special attention to symmetries in 2 dimensions. The final result will be simple - just need to follow the different symmetries of the original graph and correct where there is a break in such geometric symmetries.

Step-by-step process:
1. First, identify relevant areas like patterns, boxes, or squares in the grid. Imagine them as layers superpositioned on a background - separate the foreground patterns from the background structure.

2. Check symmetries both horizontally and vertically:
   - Horizontal symmetry: Look for mirror patterns across horizontal axes
   - Vertical symmetry: Look for mirror patterns across vertical axes
   - 2D symmetry: Consider how patterns repeat in both dimensions simultaneously

3. Identify the main structural elements:
   - Background grid/frame (often uniform values forming borders)
   - Foreground boxes/squares (distinct patterns or regions)
   - Repeating pattern units within each box

4. For each identified box or pattern area:
   - Analyze its internal 2D symmetry
   - Check if it should mirror horizontally or vertically with adjacent boxes
   - Look for breaks in the expected symmetrical pattern

5. Correct the breaks by:
   - Restoring horizontal symmetry where it's broken
   - Restoring vertical symmetry where it's broken
   - Ensuring 2D pattern consistency within each box/square

6. Apply corrections while maintaining the layered structure - preserve the background while fixing the foreground patterns.

The transformation is about detecting and fixing disruptions in 2-dimensional geometric symmetries, treating the grid as superimposed layers of patterns that each follow their own symmetrical rules.
"""

async def test_with_enhanced_instruction():
    """Test the solver with enhanced 2D symmetry instruction, trying grok-4 first"""

    # Load the challenge data
    challenges_path = Path("/Users/carlosmarinronco/arc-lang-public/data/arc-prize-2025/arc-agi_evaluation_challenges.json")

    with open(challenges_path) as f:
        challenges = json.load(f)

    # Get puzzle 135a2760
    task_id = "135a2760"
    if task_id not in challenges:
        print(f"Task {task_id} not found")
        return

    challenge_data = challenges[task_id]
    challenge = Challenge(
        task_id=task_id,
        train=challenge_data['train'],
        test=challenge_data['test']
    )

    print(f"Testing puzzle {task_id} with enhanced 2D symmetry instruction")
    print("=" * 60)
    print("Enhanced Instruction (trying grok-4 first):")
    print(ENHANCED_INSTRUCTION)
    print("=" * 60)

    # Try grok-4 first, then fall back to grok-4-fast if it fails
    models_to_try = [
        ("grok-4", Model.grok_4),
        ("grok-4-fast", Model.grok_4_fast_reasoning)
    ]

    for model_name, model in models_to_try:
        print(f"\n🔄 Trying {model_name}...")

        try:
            # Generate outputs using the enhanced instruction
            results = []
            for test_idx, test_case in enumerate(challenge.test):
                print(f"  Processing test case {test_idx + 1} with {model_name}...")

                output_grid = await output_grid_from_instructions(
                    instructions=ENHANCED_INSTRUCTION,
                    training_examples=challenge.train,
                    test_input_grid=test_case.input,
                    include_base64=False,
                    model=model,
                    use_diffs=True,
                    is_perfect=False
                )

                results.append({
                    'test_idx': test_idx,
                    'output_grid': output_grid,
                    'model': model_name
                })

                print(f"  ✓ Generated output for test case {test_idx + 1} using {model_name}")

            # Save results
            output_dir = Path("/Users/carlosmarinronco/arc-lang-public/injected_instruction_results")
            output_dir.mkdir(exist_ok=True)

            output_file = output_dir / f"{task_id}_enhanced_2d_results.json"
            with open(output_file, 'w') as f:
                json.dump({
                    'task_id': task_id,
                    'model_used': model_name,
                    'instruction': ENHANCED_INSTRUCTION,
                    'results': results
                }, f, indent=2)

            print(f"\n✅ SUCCESS with {model_name}!")
            print(f"Results saved to {output_file}")

            # Update attempts file for visualization
            attempts_path = Path("/Users/carlosmarinronco/arc-lang-public/attempts/arc-prize-2025/arc-agi_evaluation_attempts.json")

            if results and results[0].get('output_grid'):
                attempts = {
                    task_id: [{
                        "attempt_1": results[0]['output_grid'],
                        "attempt_2": results[0]['output_grid']  # Use same result for both attempts
                    }]
                }

                with open(attempts_path, 'w') as f:
                    json.dump(attempts, f)

                print(f"Updated attempts file for visualization")

            # Success - don't try other models
            return

        except Exception as e:
            print(f"  ✗ {model_name} failed: {e}")
            if model_name == "grok-4":
                print(f"  🔄 Falling back to grok-4-fast...")
            continue

    print("❌ All models failed")

if __name__ == "__main__":
    asyncio.run(test_with_enhanced_instruction())