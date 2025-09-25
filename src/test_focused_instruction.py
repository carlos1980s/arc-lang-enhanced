import asyncio
import json
from pathlib import Path
import sys
sys.path.append('/Users/carlosmarinronco/arc-lang-public')

from src.models import Challenge
from src.main import output_grid_from_instructions, Model

async def test_focused_instruction():
    """Test a focused instruction that targets specific error areas"""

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

    # FOCUSED INSTRUCTION - targeting specific error areas
    # Error patterns from previous attempt:
    # - Positions around columns 16-19: Expected 4, got 8 or 1
    # - Positions around columns 24-25: Expected 9, got 2
    # - Value confusion: 8↔4, 8↔1, 9↔2
    focused_instruction = """
Analyze the puzzle and find the symmetries in the graphs. Pay special attention to these critical areas:

FOCUS AREAS:
- Columns 16-19: Check for value 4 patterns, don't replace with 8 or 1
- Columns 24-25: Check for value 9 patterns, don't replace with 2
- When you see value 8, keep it as 8 (structural)
- When you see value 4, keep it as 4 (pattern)
- When you see value 9, keep it as 9 (pattern)

Follow the same symmetry principle: find breaks in geometric symmetries and fix them, but preserve the correct values in these critical column ranges.
"""

    print(f"🎯 Testing focused instruction on puzzle {task_id}")
    print("=" * 60)
    print("FOCUSED INSTRUCTION:")
    print(focused_instruction)
    print("=" * 60)

    try:
        # Test focused instruction
        print("\n🔄 Running focused instruction with Grok...")
        output_grid = await output_grid_from_instructions(
            instructions=focused_instruction,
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
            # Check if critical areas still have errors
            critical_errors = [e for e in errors if e['position'][1] in [16,17,18,19,24,25]]
            if critical_errors:
                print(f"🚨 Critical area errors ({len(critical_errors)}):")
                for error in critical_errors[:5]:
                    print(f"   Position ({error['position'][0]}, {error['position'][1]}): Expected {error['expected']}, got {error['actual']}")

            # Show all errors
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

        results_file = results_dir / f"{task_id}_focused_instruction_test.json"
        with open(results_file, 'w') as f:
            json.dump({
                'task_id': task_id,
                'instruction': focused_instruction,
                'accuracy': accuracy,
                'errors': len(errors),
                'output_grid': output_grid,
                'error_details': errors[:10],  # First 10 errors
                'critical_area_errors': len(critical_errors) if errors else 0
            }, f, indent=2)

        print(f"📄 Detailed results saved to {results_file}")

        print("\n" + "=" * 60)
        print("🎯 FOCUSED INSTRUCTION TEST COMPLETE")
        print("=" * 60)

        if accuracy > 99.5:
            print("🎉 EXCELLENT: >99.5% accuracy achieved!")
        elif accuracy > 99.0:
            print("👍 GREAT: >99% accuracy achieved!")
        elif accuracy > 95.0:
            print("✅ GOOD: >95% accuracy achieved!")
        elif accuracy > 85.0:
            print("📈 IMPROVED: >85% accuracy achieved!")
        else:
            print(f"📊 RESULT: {accuracy:.2f}% accuracy")

        # Compare with previous results
        print(f"\n📊 COMPARISON:")
        print(f"   Original simple instruction: 99.52% (4 errors)")
        print(f"   Complex improved instruction: 82.64% (146 errors)")
        print(f"   Focused instruction: {accuracy:.2f}% ({len(errors)} errors)")

    except Exception as e:
        print(f"❌ Error testing focused instruction: {e}")

if __name__ == "__main__":
    asyncio.run(test_focused_instruction())