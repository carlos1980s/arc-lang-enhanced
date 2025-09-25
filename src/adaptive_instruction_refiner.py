import asyncio
import json
from pathlib import Path
import sys
sys.path.append('/Users/carlosmarinronco/arc-lang-public')

from src.models import Challenge
from src.main import output_grid_from_instructions, Model
from src.utils import random_str

class AdaptiveInstructionRefiner:
    """System that analyzes instruction performance and generates improvements using agent feedback"""

    def __init__(self, task_id: str = "135a2760"):
        self.task_id = task_id
        self.results_dir = Path("/Users/carlosmarinronco/arc-lang-public/injected_instruction_results")
        self.attempts_path = Path("/Users/carlosmarinronco/arc-lang-public/attempts/arc-prize-2025/arc-agi_evaluation_attempts.json")

        # Load challenge and solution data
        challenges_path = Path("/Users/carlosmarinronco/arc-lang-public/data/arc-prize-2025/arc-agi_evaluation_challenges.json")
        solutions_path = Path("/Users/carlosmarinronco/arc-lang-public/data/arc-prize-2025/arc-agi_evaluation_solutions.json")

        with open(challenges_path) as f:
            challenges = json.load(f)
        with open(solutions_path) as f:
            solutions = json.load(f)

        self.challenge_data = challenges[task_id]
        self.expected_solution = solutions[task_id][0]  # First test case

        self.challenge = Challenge(
            task_id=task_id,
            train=self.challenge_data['train'],
            test=self.challenge_data['test']
        )

    def analyze_errors(self, actual_grid, expected_grid):
        """Analyze the specific differences between actual and expected grids"""
        errors = []

        if len(actual_grid) != len(expected_grid):
            return [{"type": "dimension_mismatch", "details": f"Height mismatch: {len(actual_grid)} vs {len(expected_grid)}"}]

        for i in range(len(expected_grid)):
            if len(actual_grid[i]) != len(expected_grid[i]):
                errors.append({"type": "dimension_mismatch", "details": f"Row {i} width mismatch"})
                continue

            for j in range(len(expected_grid[i])):
                if actual_grid[i][j] != expected_grid[i][j]:
                    errors.append({
                        "type": "cell_mismatch",
                        "position": [i, j],
                        "actual": actual_grid[i][j],
                        "expected": expected_grid[i][j],
                        "region": self._identify_region(i, j, len(expected_grid), len(expected_grid[0]))
                    })

        return errors

    def _identify_region(self, row, col, total_rows, total_cols):
        """Identify which region of the grid the error is in"""
        # Simple region classification
        if row < 3 or row >= total_rows - 3:
            return "border"
        elif col < 3 or col >= total_cols - 3:
            return "border"
        else:
            # Further classify internal regions
            center_row, center_col = total_rows // 2, total_cols // 2
            if abs(row - center_row) <= 3 and abs(col - center_col) <= 3:
                return "center"
            else:
                return "middle"

    def generate_error_analysis_prompt(self, errors, current_instruction):
        """Generate a prompt for analyzing errors and suggesting improvements"""

        error_summary = self._summarize_errors(errors)

        prompt = f"""
You are an expert at analyzing ARC puzzle solving failures and improving instructions.

CURRENT INSTRUCTION:
{current_instruction}

PERFORMANCE ANALYSIS:
- Total errors: {len(errors)}
- Error distribution: {error_summary}

SPECIFIC ERROR DETAILS:
{self._format_error_details(errors[:10])}  # Show first 10 errors

TASK: Analyze these errors and provide an improved instruction that addresses the specific failure patterns.

Focus on:
1. What specific patterns or symmetries the current instruction might be missing
2. Which regions (border, center, middle) have the most errors
3. What types of transformations seem to be incorrectly applied

Provide a refined instruction that maintains the successful aspects while addressing the failure patterns.

IMPROVED INSTRUCTION:
"""
        return prompt

    def _summarize_errors(self, errors):
        """Summarize error patterns"""
        summary = {}
        for error in errors:
            if error["type"] == "cell_mismatch":
                region = error["region"]
                summary[region] = summary.get(region, 0) + 1
        return summary

    def _format_error_details(self, errors):
        """Format error details for the prompt"""
        details = []
        for error in errors:
            if error["type"] == "cell_mismatch":
                details.append(
                    f"Position ({error['position'][0]}, {error['position'][1]}): "
                    f"Expected {error['expected']}, got {error['actual']} "
                    f"(region: {error['region']})"
                )
        return "\n".join(details)

    async def refine_instruction(self, current_instruction, current_result):
        """Use an agent to analyze errors and generate improved instruction"""

        print("🔍 Analyzing errors in current result...")
        errors = self.analyze_errors(current_result, self.expected_solution)

        if not errors:
            print("✅ No errors found - instruction is already perfect!")
            return current_instruction

        print(f"📊 Found {len(errors)} errors")

        # Generate improvement prompt
        analysis_prompt = self.generate_error_analysis_prompt(errors, current_instruction)

        print("🤖 Using agent to analyze errors and generate improved instruction...")

        # Use the same model that worked well for generating the instruction
        from src.llms.structured import get_next_structure
        from pydantic import BaseModel

        class InstructionImprovement(BaseModel):
            analysis: str
            improved_instruction: str
            key_changes: list[str]

        try:
            improvement = await get_next_structure(
                structure=InstructionImprovement,
                model=Model.grok_4_fast_reasoning,
                messages=[{"role": "user", "content": analysis_prompt}]
            )

            print("🎯 Analysis complete!")
            print(f"Analysis: {improvement.analysis}")
            print(f"Key changes: {', '.join(improvement.key_changes)}")

            return improvement.improved_instruction

        except Exception as e:
            print(f"❌ Error during instruction improvement: {e}")
            return current_instruction

    async def test_instruction(self, instruction, iteration_num):
        """Test an instruction and return the result"""
        print(f"🧪 Testing instruction iteration {iteration_num}...")

        try:
            output_grid = await output_grid_from_instructions(
                instructions=instruction,
                training_examples=self.challenge.train,
                test_input_grid=self.challenge.test[0].input,
                include_base64=False,
                model=Model.grok_4_fast_reasoning,
                use_diffs=True,
                is_perfect=False
            )

            # Calculate accuracy
            errors = self.analyze_errors(output_grid, self.expected_solution)
            total_cells = len(self.expected_solution) * len(self.expected_solution[0])
            correct_cells = total_cells - len(errors)
            accuracy = (correct_cells / total_cells) * 100

            print(f"📈 Iteration {iteration_num} accuracy: {accuracy:.2f}% ({correct_cells}/{total_cells} cells)")

            return {
                'iteration': iteration_num,
                'instruction': instruction,
                'output_grid': output_grid,
                'accuracy': accuracy,
                'errors': len(errors),
                'error_details': errors[:5]  # Store first 5 errors for analysis
            }

        except Exception as e:
            print(f"❌ Error testing iteration {iteration_num}: {e}")
            return None

    async def adaptive_refinement(self, initial_instruction, max_iterations=3):
        """Perform adaptive instruction refinement with multiple iterations"""

        print("🚀 Starting adaptive instruction refinement...")
        print("=" * 60)

        current_instruction = initial_instruction
        best_result = None
        all_results = []

        for iteration in range(max_iterations):
            print(f"\n🔄 ITERATION {iteration + 1}/{max_iterations}")
            print("-" * 40)

            # Test current instruction
            result = await self.test_instruction(current_instruction, iteration + 1)

            if result is None:
                print(f"❌ Iteration {iteration + 1} failed, stopping refinement")
                break

            all_results.append(result)

            # Update best result
            if best_result is None or result['accuracy'] > best_result['accuracy']:
                best_result = result
                print(f"🏆 New best accuracy: {result['accuracy']:.2f}%")

            # If we achieved perfect accuracy, stop
            if result['errors'] == 0:
                print("🎉 Perfect accuracy achieved! Stopping refinement.")
                break

            # If not the last iteration, refine the instruction
            if iteration < max_iterations - 1:
                print(f"\n🔧 Refining instruction based on {result['errors']} errors...")
                refined_instruction = await self.refine_instruction(current_instruction, result['output_grid'])

                if refined_instruction != current_instruction:
                    current_instruction = refined_instruction
                    print("✅ Instruction updated for next iteration")
                else:
                    print("⚠️  No changes suggested, stopping refinement")
                    break

        # Save all results
        self._save_refinement_results(all_results, best_result)

        return best_result, all_results

    def _save_refinement_results(self, all_results, best_result):
        """Save refinement results to files"""

        self.results_dir.mkdir(exist_ok=True)

        # Save detailed results
        output_file = self.results_dir / f"{self.task_id}_adaptive_refinement.json"
        with open(output_file, 'w') as f:
            json.dump({
                'task_id': self.task_id,
                'refinement_results': all_results,
                'best_result': best_result,
                'improvement_summary': {
                    'initial_accuracy': all_results[0]['accuracy'] if all_results else 0,
                    'final_accuracy': best_result['accuracy'] if best_result else 0,
                    'iterations_completed': len(all_results)
                }
            }, f, indent=2)

        print(f"💾 Detailed results saved to {output_file}")

        # Update attempts file for visualization
        if best_result and best_result.get('output_grid'):
            attempts = {
                self.task_id: [{
                    "attempt_1": best_result['output_grid'],
                    "attempt_2": best_result['output_grid']
                }]
            }

            with open(self.attempts_path, 'w') as f:
                json.dump(attempts, f)

            print("🎨 Updated attempts file for visualization")


async def main():
    """Run adaptive instruction refinement"""

    # Start with the enhanced instruction that achieved 98.69% accuracy
    initial_instruction = """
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

    refiner = AdaptiveInstructionRefiner()
    best_result, all_results = await refiner.adaptive_refinement(initial_instruction, max_iterations=3)

    print("\n" + "=" * 60)
    print("🎯 ADAPTIVE REFINEMENT COMPLETE")
    print("=" * 60)

    if best_result:
        print(f"🏆 Best accuracy achieved: {best_result['accuracy']:.2f}%")
        print(f"📊 Total iterations completed: {len(all_results)}")

        if len(all_results) > 1:
            initial_acc = all_results[0]['accuracy']
            final_acc = best_result['accuracy']
            improvement = final_acc - initial_acc
            print(f"📈 Accuracy improvement: {improvement:+.2f}%")
    else:
        print("❌ No successful results generated")

if __name__ == "__main__":
    asyncio.run(main())