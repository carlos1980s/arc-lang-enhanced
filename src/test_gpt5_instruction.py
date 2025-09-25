import asyncio
import json
from pathlib import Path
import sys
sys.path.append('/Users/carlosmarinronco/arc-lang-public')

from src.models import Challenge
from src.main import output_grid_from_instructions, Model

async def test_gpt5_vs_grok():
    """Compare the same improved instruction on GPT-5 vs Grok"""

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

    # Same improved instruction that achieved 82.64% on Grok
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
    print("🚀 COMPARING GPT-5 vs GROK PERFORMANCE")
    print("=" * 80)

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

    # Test models to try - include available GPT and Grok models
    models_to_test = [
        ("GPT-5", Model.gpt_5),
        ("Grok-4-Fast", Model.grok_4_fast_reasoning),
        ("GPT-4", Model.o4_mini),  # Fallback if GPT-5 not available
    ]

    results = {}

    for model_name, model in models_to_test:
        print(f"\n🔄 TESTING {model_name.upper()}")
        print("-" * 40)

        try:
            print(f"🚀 Running instruction with {model_name}...")

            output_grid = await output_grid_from_instructions(
                instructions=improved_instruction,
                training_examples=challenge.train,
                test_input_grid=challenge.test[0].input,
                include_base64=False,
                model=model,
                use_diffs=True,
                is_perfect=False
            )

            accuracy, details, errors = calculate_accuracy(output_grid, expected_solution)

            results[model_name] = {
                'model': model_name,
                'accuracy': accuracy,
                'details': details,
                'error_count': len(errors),
                'output_grid': output_grid,
                'errors': errors[:10]  # First 10 errors
            }

            print(f"📈 {model_name} Accuracy: {accuracy:.2f}%")
            print(f"📊 {model_name} Details: {details}")

            if errors:
                print(f"❌ {model_name} Errors ({len(errors)}):")
                for i, error in enumerate(errors[:3]):  # Show first 3 errors
                    print(f"   Position ({error['position'][0]}, {error['position'][1]}): Expected {error['expected']}, got {error['actual']}")
                if len(errors) > 3:
                    print(f"   ... and {len(errors) - 3} more errors")

        except Exception as e:
            print(f"❌ {model_name} failed: {e}")
            results[model_name] = {
                'model': model_name,
                'accuracy': 0.0,
                'details': f"Error: {e}",
                'error_count': -1,
                'output_grid': None,
                'errors': []
            }

    # Compare results
    print("\n" + "=" * 80)
    print("📊 MODEL COMPARISON RESULTS")
    print("=" * 80)

    successful_results = {k: v for k, v in results.items() if v['accuracy'] > 0}

    if len(successful_results) >= 2:
        # Sort by accuracy
        sorted_results = sorted(successful_results.items(), key=lambda x: x[1]['accuracy'], reverse=True)

        print(f"🏆 RANKING:")
        for rank, (model_name, result) in enumerate(sorted_results, 1):
            print(f"   {rank}. {model_name}: {result['accuracy']:.2f}% ({result['error_count']} errors)")

        # Show improvement
        best_model, best_result = sorted_results[0]
        worst_model, worst_result = sorted_results[-1]

        if best_result['accuracy'] > worst_result['accuracy']:
            improvement = best_result['accuracy'] - worst_result['accuracy']
            print(f"\n🎯 BEST PERFORMER: {best_model}")
            print(f"📈 PERFORMANCE GAP: {improvement:.2f}% better than {worst_model}")

            # Update visualization with best result
            if best_result['output_grid']:
                attempts_path = Path("/Users/carlosmarinronco/arc-lang-public/attempts/arc-prize-2025/arc-agi_evaluation_attempts.json")
                attempts = {
                    task_id: [{
                        "attempt_1": best_result['output_grid'],
                        "attempt_2": best_result['output_grid']
                    }]
                }

                with open(attempts_path, 'w') as f:
                    json.dump(attempts, f)

                print(f"🎨 Updated visualization with best result ({best_model})")

    # Save detailed comparison
    results_dir = Path("/Users/carlosmarinronco/arc-lang-public/injected_instruction_results")
    results_dir.mkdir(exist_ok=True)

    comparison_file = results_dir / f"{task_id}_model_comparison.json"
    with open(comparison_file, 'w') as f:
        json.dump({
            'task_id': task_id,
            'instruction': improved_instruction,
            'model_results': results,
            'comparison_summary': {
                'models_tested': list(results.keys()),
                'successful_models': list(successful_results.keys()),
                'best_model': max(successful_results.items(), key=lambda x: x[1]['accuracy'])[0] if successful_results else None,
                'best_accuracy': max([r['accuracy'] for r in successful_results.values()]) if successful_results else 0
            }
        }, f, indent=2)

    print(f"\n💾 Detailed comparison saved to {comparison_file}")

    print("\n" + "=" * 80)
    print("🏁 MODEL COMPARISON COMPLETE")
    print("=" * 80)

    if successful_results:
        best_accuracy = max([r['accuracy'] for r in successful_results.values()])
        if best_accuracy > 90:
            print("🎉 EXCELLENT: One or more models achieved >90% accuracy!")
        elif best_accuracy > 85:
            print("👍 GOOD: Best model achieved >85% accuracy!")
        else:
            print(f"📊 RESULTS: Best accuracy was {best_accuracy:.2f}%")
    else:
        print("❌ All models failed")


if __name__ == "__main__":
    asyncio.run(test_gpt5_vs_grok())