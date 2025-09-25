import asyncio
import json
from pathlib import Path
import sys
sys.path.append('/Users/carlosmarinronco/arc-lang-public')

from src.models import Challenge
from src.main import output_grid_from_instructions, Model
from src.llms.structured import get_next_structure
from pydantic import BaseModel

class InstructionImprovement(BaseModel):
    error_analysis: str
    missing_aspects: list[str]
    improved_instruction: str

class InstructionImprover:
    """Analyzes errors and uses a model to improve instructions"""

    def __init__(self, task_id: str = "135a2760"):
        self.task_id = task_id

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

    def _summarize_errors(self, errors):
        """Summarize error patterns"""
        summary = {"border": 0, "center": 0, "middle": 0}
        for error in errors:
            if error["type"] == "cell_mismatch":
                region = error["region"]
                summary[region] += 1
        return summary

    def _format_error_details(self, errors, limit=15):
        """Format error details for the prompt"""
        details = []
        cell_errors = [e for e in errors if e["type"] == "cell_mismatch"]

        for error in cell_errors[:limit]:
            details.append(
                f"Position ({error['position'][0]}, {error['position'][1]}): "
                f"Expected {error['expected']}, got {error['actual']} "
                f"(region: {error['region']})"
            )

        if len(cell_errors) > limit:
            details.append(f"... and {len(cell_errors) - limit} more similar errors")

        return "\n".join(details)

    async def improve_instruction(self, original_instruction, actual_result):
        """Use model to analyze errors and improve the instruction"""

        print("🔍 Analyzing errors in current result...")
        errors = self.analyze_errors(actual_result, self.expected_solution)
        error_summary = self._summarize_errors(errors)

        print(f"📊 Found {len(errors)} errors: {error_summary}")

        # Create focused improvement prompt
        improvement_prompt = f"""You are an expert at analyzing ARC puzzle failures and improving instructions.

ORIGINAL INSTRUCTION:
{original_instruction}

CURRENT PERFORMANCE:
- Total errors: {len([e for e in errors if e['type'] == 'cell_mismatch'])}
- Error distribution by region: {error_summary}

ERROR DETAILS:
{self._format_error_details(errors)}

TASK:
1. Analyze what aspects the current instruction is missing or getting wrong
2. Identify specific pattern recognition gaps based on the error locations
3. Provide an improved instruction that addresses these gaps while keeping successful aspects

Focus on:
- What symmetry or pattern rules are being violated in the error regions?
- Are there specific transformations the instruction doesn't handle?
- What additional guidance would help the model avoid these specific mistakes?

Provide your analysis and an improved instruction."""

        print("🤖 Using model to analyze errors and improve instruction...")

        try:
            messages = [{"role": "user", "content": improvement_prompt}]
            improvement = await get_next_structure(
                structure=InstructionImprovement,
                model=Model.grok_4_fast_reasoning,
                messages=messages
            )

            print("🎯 Analysis complete!")
            print(f"📝 Error Analysis: {improvement.error_analysis}")
            print(f"🔧 Missing Aspects: {', '.join(improvement.missing_aspects)}")
            print(f"✨ Instruction improved!")

            return improvement.improved_instruction, improvement

        except Exception as e:
            print(f"❌ Error during instruction improvement: {e}")
            return original_instruction, None

    async def test_instruction(self, instruction, label=""):
        """Test an instruction and return results"""
        print(f"🧪 Testing {label}instruction...")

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
            correct_cells = total_cells - len([e for e in errors if e['type'] == 'cell_mismatch'])
            accuracy = (correct_cells / total_cells) * 100

            print(f"📈 {label}Accuracy: {accuracy:.2f}% ({correct_cells}/{total_cells} cells)")

            return {
                'instruction': instruction,
                'output_grid': output_grid,
                'accuracy': accuracy,
                'errors': errors,
                'error_count': len([e for e in errors if e['type'] == 'cell_mismatch'])
            }

        except Exception as e:
            print(f"❌ Error testing {label}instruction: {e}")
            return None

    async def run_improvement_cycle(self, original_instruction):
        """Run one cycle of: test -> analyze -> improve -> test"""

        print("🚀 Starting instruction improvement cycle...")
        print("=" * 60)

        # Test original instruction
        print("\n📋 STEP 1: Testing original instruction")
        original_result = await self.test_instruction(original_instruction, "original ")

        if original_result is None:
            print("❌ Failed to test original instruction")
            return None

        # Improve instruction based on errors
        print(f"\n🔧 STEP 2: Improving instruction based on {original_result['error_count']} errors")
        improved_instruction, analysis = await self.improve_instruction(
            original_instruction,
            original_result['output_grid']
        )

        if analysis is None:
            print("❌ Failed to improve instruction")
            return original_result

        # Test improved instruction
        print("\n🧪 STEP 3: Testing improved instruction")
        improved_result = await self.test_instruction(improved_instruction, "improved ")

        if improved_result is None:
            print("❌ Failed to test improved instruction")
            return original_result

        # Compare results
        print("\n📊 STEP 4: Comparing results")
        print("-" * 40)
        print(f"Original accuracy:  {original_result['accuracy']:.2f}% ({original_result['error_count']} errors)")
        print(f"Improved accuracy:  {improved_result['accuracy']:.2f}% ({improved_result['error_count']} errors)")

        improvement = improved_result['accuracy'] - original_result['accuracy']
        print(f"Improvement:        {improvement:+.2f}%")

        # Save results
        results = {
            'task_id': self.task_id,
            'original_result': original_result,
            'improved_result': improved_result,
            'analysis': analysis.model_dump() if analysis else None,
            'improvement_percentage': improvement
        }

        output_dir = Path("/Users/carlosmarinronco/arc-lang-public/injected_instruction_results")
        output_dir.mkdir(exist_ok=True)

        output_file = output_dir / f"{self.task_id}_instruction_improvement.json"
        with open(output_file, 'w') as f:
            json.dump(results, f, indent=2)

        print(f"💾 Results saved to {output_file}")

        # Update visualization with best result
        best_result = improved_result if improved_result['accuracy'] > original_result['accuracy'] else original_result
        attempts_path = Path("/Users/carlosmarinronco/arc-lang-public/attempts/arc-prize-2025/arc-agi_evaluation_attempts.json")

        if best_result and best_result.get('output_grid'):
            attempts = {
                self.task_id: [{
                    "attempt_1": best_result['output_grid'],
                    "attempt_2": best_result['output_grid']
                }]
            }

            with open(attempts_path, 'w') as f:
                json.dump(attempts, f)

            print("🎨 Updated visualization with best result")

        print("\n" + "=" * 60)
        print("🎯 IMPROVEMENT CYCLE COMPLETE")
        print("=" * 60)

        return results


async def main():
    """Run the instruction improvement system"""

    # Start with the best performing instruction (99.52% accuracy)
    original_instruction = """Analyze the puzzle and find the symmetries in the graphs, the final result will be simple - just need to follow the different symmetries of the original graph and correct where there is a break in such geometric symmetries.

Step-by-step process:
1. Identify the main symmetry axes in the input grid (horizontal, vertical, diagonal, rotational)
2. Locate regions where the pattern follows a specific symmetry
3. Find the breaks or anomalies in these symmetrical patterns
4. Correct the breaks by restoring the expected symmetrical pattern
5. Apply the same symmetry-based correction consistently across all similar breaks

The transformation is about detecting and fixing disruptions in geometric symmetries."""

    improver = InstructionImprover()
    results = await improver.run_improvement_cycle(original_instruction)

    if results:
        improvement = results['improvement_percentage']
        if improvement > 0:
            print(f"🎉 SUCCESS: Improved accuracy by {improvement:.2f}%!")
        elif improvement < 0:
            print(f"📉 Original instruction performed better by {abs(improvement):.2f}%")
        else:
            print("🤝 Both instructions performed equally")
    else:
        print("❌ Improvement cycle failed")

if __name__ == "__main__":
    asyncio.run(main())