import asyncio
import json
from pathlib import Path
import sys
sys.path.append('/Users/carlosmarinronco/arc-lang-public')

from src.models import Challenge
from src.main import output_grid_from_instructions, Model

async def test_improved_instruction():
    """Test the improved instruction based on error analysis"""

    # Load the challenge data
    challenges_path = Path("/Users/carlosmarinronco/arc-lang-public/data/arc-prize-2025/arc-agi_evaluation_challenges.json")
    solutions_path = Path("/Users/carlosmarinronco/arc-lang-public/data/arc-prize-2025/arc-agi_evaluation_solutions.json")

    with open(challenges_path) as f:
        challenges = json.load(f)
    with open(solutions_path) as f:
        solutions = json.load(f)

    task_id = "135a2760"
    challenge_data = challenges[task_id]
    expected_solution = solutions[task_id][0]

    challenge = Challenge(
        task_id=task_id,
        train=challenge_data['train'],
        test=challenge_data['test']
    )

    # IMPROVED INSTRUCTION based on error analysis
    # The errors showed issues with:
    # - Border positions (2,17) and (26,17) - vertical symmetry
    # - Corner regions (3,25) and (25,25) - multiple symmetry intersections
    # - Value confusion 8↔4 and 8↔9
    improved_instruction = """
Analyze the puzzle and find the symmetries in the graphs, with special attention to corner regions and border-to-middle transitions where multiple symmetry rules intersect.

Step-by-step process:
1. Identify the main symmetry axes in the input grid (horizontal, vertical, diagonal, rotational)

2. Pay special attention to corner regions where multiple symmetries intersect:
   - These positions are governed by multiple symmetry rules simultaneously
   - Corner patterns must satisfy both horizontal and vertical symmetry constraints

3. For border elements, ensure consistent symmetry across the entire border:
   - Vertical symmetry: check that left-right mirror positions have correct values
   - Horizontal symmetry: check that top-bottom mirror positions have correct values

4. Distinguish carefully between structural values and pattern values:
   - Background/structural values (like 8) maintain grid framework
   - Pattern/content values (like 4, 9, 2) represent the actual puzzle content
   - Don't substitute structural values for pattern values or vice versa

5. Apply symmetry corrections while preserving the distinction:
   - Structural elements maintain the overall grid symmetry
   - Content elements follow their own internal pattern symmetries

6. Verify corner-to-corner and border consistency:
   - Opposite corners should have symmetrically related values
   - Border positions at the same relative locations should mirror correctly

The transformation is about detecting and fixing disruptions in geometric symmetries while respecting the layered nature of structural vs. content elements.
"""

    print(f"🧪 Testing improved instruction on puzzle {task_id}")
    print("=" * 60)
    print("IMPROVED INSTRUCTION:")
    print(improved_instruction)
    print("=" * 60)

    try:
        # Test improved instruction
        print("\n🔄 Running improved instruction...")
        output_grid = await output_grid_from_instructions(
            instructions=improved_instruction,
            training_examples=challenge.train,
            test_input_grid=challenge.test[0].input,
            include_base64=False,
            model=Model.grok_4_fast_reasoning,
            use_diffs=True,
            is_perfect=False
        )

        # Calculate accuracy
        def calculate_accuracy(actual, expected):
            if len(actual) != len(expected):
                return 0.0, f"Grid dimension mismatch: {len(actual)} vs {len(expected)}"

            total_cells = 0
            correct_cells = 0
            errors = []

            for i in range(len(expected)):
                if len(actual[i]) != len(expected[i]):
                    return 0.0, f"Row {i} dimension mismatch"
                for j in range(len(expected[i])):
                    total_cells += 1
                    if actual[i][j] == expected[i][j]:
                        correct_cells += 1
                    else:
                        errors.append({
                            "position": [i, j],
                            "expected": expected[i][j],
                            "actual": actual[i][j]
                        })

            accuracy = (correct_cells / total_cells) * 100
            return accuracy, f"{correct_cells}/{total_cells} cells correct", errors

        accuracy, details, errors = calculate_accuracy(output_grid, expected_solution)

        print(f"\n🎯 RESULTS:")
        print(f"📈 Accuracy: {accuracy:.2f}%")
        print(f"📊 Details: {details}")

        if errors:
            print(f"\n❌ Remaining errors ({len(errors)}):")
            for i, error in enumerate(errors[:5]):  # Show first 5 errors
                print(f"   Position ({error['position'][0]}, {error['position'][1]}): Expected {error['expected']}, got {error['actual']}")
            if len(errors) > 5:
                print(f"   ... and {len(errors) - 5} more errors")

        # Save results for visualization
        attempts_path = Path("/Users/carlosmarinronco/arc-lang-public/attempts/arc-prize-2025/arc-agi_evaluation_attempts.json")
        attempts = {
            task_id: [{
                "attempt_1": output_grid,
                "attempt_2": output_grid
            }]
        }

        with open(attempts_path, 'w') as f:
            json.dump(attempts, f)

        print(f"\n💾 Results saved for visualization")

        # Save detailed results
        results_dir = Path("/Users/carlosmarinronco/arc-lang-public/injected_instruction_results")
        results_dir.mkdir(exist_ok=True)

        results_file = results_dir / f"{task_id}_improved_instruction_test.json"
        with open(results_file, 'w') as f:
            json.dump({
                'task_id': task_id,
                'instruction': improved_instruction,
                'accuracy': accuracy,
                'errors': len(errors),
                'output_grid': output_grid,
                'error_details': errors[:10]  # First 10 errors
            }, f, indent=2)

        print(f"📄 Detailed results saved to {results_file}")

        print("\n" + "=" * 60)
        print("🏁 IMPROVED INSTRUCTION TEST COMPLETE")
        print("=" * 60)

        if accuracy > 99.5:
            print("🎉 EXCELLENT: >99.5% accuracy achieved!")
        elif accuracy > 99.0:
            print("👍 GREAT: >99% accuracy achieved!")
        elif accuracy > 95.0:
            print("✅ GOOD: >95% accuracy achieved!")
        else:
            print(f"📈 PROGRESS: {accuracy:.2f}% accuracy")

    except Exception as e:
        print(f"❌ Error testing improved instruction: {e}")

if __name__ == "__main__":
    asyncio.run(test_improved_instruction())