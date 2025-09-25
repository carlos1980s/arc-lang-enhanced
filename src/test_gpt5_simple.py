import asyncio
import json
from pathlib import Path
import sys
sys.path.append('/Users/carlosmarinronco/arc-lang-public')

from src.models import Challenge
from src.main import output_grid_from_instructions, Model

async def test_gpt5_simple():
    """Test GPT-5 with the simple instruction that worked best on Grok"""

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

    # THE WINNING SIMPLE INSTRUCTION (achieved 99.52% on Grok)
    simple_instruction = """Analyze the puzzle and find the symmetries in the graphs, the final result will be simple - just need to follow the different symmetries of the original graph and correct where there is a break in such geometric symmetries.

Step-by-step process:
1. Identify the main symmetry axes in the input grid (horizontal, vertical, diagonal, rotational)
2. Locate regions where the pattern follows a specific symmetry
3. Find the breaks or anomalies in these symmetrical patterns
4. Correct the breaks by restoring the expected symmetrical pattern
5. Apply the same symmetry-based correction consistently across all similar breaks

The transformation is about detecting and fixing disruptions in geometric symmetries."""

    print(f"🧪 Testing GPT-5 with SIMPLE instruction on puzzle {task_id}")
    print("=" * 80)
    print("🏆 SIMPLE INSTRUCTION (99.52% on Grok):")
    print(simple_instruction)
    print("=" * 80)

    try:
        print("\n🚀 Running simple instruction with GPT-5...")

        output_grid = await output_grid_from_instructions(
            instructions=simple_instruction,
            training_examples=challenge.train,
            test_input_grid=challenge.test[0].input,
            include_base64=False,
            model=Model.gpt_5,
            use_diffs=True,
            is_perfect=False
        )

        # Calculate accuracy
        def calculate_accuracy(actual, expected):
            if len(actual) != len(expected):
                return 0.0, f"Grid dimension mismatch: {len(actual)} vs {len(expected)}", []

            total_cells = 0
            correct_cells = 0
            errors = []

            for i in range(len(expected)):
                if len(actual[i]) != len(expected[i]):
                    return 0.0, f"Row {i} dimension mismatch", []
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

        print(f"\n🎯 GPT-5 WITH SIMPLE INSTRUCTION RESULTS:")
        print(f"📈 Accuracy: {accuracy:.2f}%")
        print(f"📊 Details: {details}")

        if errors:
            print(f"\n❌ Errors ({len(errors)}):")
            for i, error in enumerate(errors[:5]):  # Show first 5 errors
                print(f"   Position ({error['position'][0]}, {error['position'][1]}): Expected {error['expected']}, got {error['actual']}")
            if len(errors) > 5:
                print(f"   ... and {len(errors) - 5} more errors")
        else:
            print("\n🎉 PERFECT SOLUTION! No errors!")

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

        results_file = results_dir / f"{task_id}_gpt5_simple_test.json"
        with open(results_file, 'w') as f:
            json.dump({
                'task_id': task_id,
                'model': 'GPT-5',
                'instruction': simple_instruction,
                'accuracy': accuracy,
                'errors': len(errors),
                'output_grid': output_grid,
                'error_details': errors[:10]  # First 10 errors
            }, f, indent=2)

        print(f"📄 Detailed results saved to {results_file}")

        # Compare with previous results
        print("\n" + "=" * 80)
        print("📊 SIMPLE INSTRUCTION COMPARISON:")
        print("=" * 80)
        print(f"   Grok-4-Fast + Simple:     99.52% (4 errors)")
        print(f"   GPT-5 + Simple:           {accuracy:.2f}% ({len(errors)} errors)")
        print(f"   GPT-5 + Complex:          98.93% (9 errors)")
        print(f"   Grok-4-Fast + Complex:    98.22% (15 errors)")

        improvement = accuracy - 98.93
        print(f"\n🔍 GPT-5 Simple vs Complex: {improvement:+.2f}% difference")

        if accuracy > 99.8:
            print("🎉 OUTSTANDING: >99.8% accuracy achieved!")
        elif accuracy > 99.5:
            print("🏆 EXCELLENT: >99.5% accuracy achieved!")
        elif accuracy > 99.0:
            print("👍 GREAT: >99% accuracy achieved!")
        else:
            print(f"📊 RESULT: {accuracy:.2f}% accuracy")

        print("=" * 80)

    except Exception as e:
        print(f"❌ Error testing GPT-5 simple instruction: {e}")

if __name__ == "__main__":
    asyncio.run(test_gpt5_simple())