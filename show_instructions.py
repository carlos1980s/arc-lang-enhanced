#!/usr/bin/env python3
"""Script to examine the puzzles and show what instructions might look like"""

import json
import os
from pathlib import Path

def show_puzzle_data(task_id):
    """Show the puzzle data for a given task ID"""

    # Load the challenges file
    challenges_path = Path("data/arc-prize-2025/arc-agi_evaluation_challenges.json")

    if not challenges_path.exists():
        print(f"❌ Challenges file not found: {challenges_path}")
        return

    with open(challenges_path) as f:
        challenges = json.load(f)

    if task_id not in challenges:
        print(f"❌ Task {task_id} not found in challenges")
        available = list(challenges.keys())[:10]
        print(f"Available tasks (first 10): {available}")
        return

    puzzle = challenges[task_id]

    print(f"🧩 **Puzzle {task_id}**")
    print("=" * 50)

    # Show training examples
    print(f"\n📚 **Training Examples:** {len(puzzle['train'])}")
    for i, example in enumerate(puzzle['train'], 1):
        input_grid = example['input']
        output_grid = example['output']

        print(f"\n**Example {i}:**")
        print(f"Input ({len(input_grid)}x{len(input_grid[0])}):")
        for row in input_grid:
            print(f"  {row}")

        print(f"Output ({len(output_grid)}x{len(output_grid[0])}):")
        for row in output_grid:
            print(f"  {row}")

    # Show test cases
    print(f"\n🎯 **Test Cases:** {len(puzzle['test'])}")
    for i, test in enumerate(puzzle['test'], 1):
        input_grid = test['input']
        print(f"\nTest {i} Input ({len(input_grid)}x{len(input_grid[0])}):")
        for row in input_grid:
            print(f"  {row}")

    return puzzle

def analyze_pattern(puzzle):
    """Try to identify the transformation pattern"""
    print(f"\n🔍 **Pattern Analysis:**")

    train_examples = puzzle['train']

    if len(train_examples) >= 1:
        example = train_examples[0]
        input_grid = example['input']
        output_grid = example['output']

        print(f"- Input size: {len(input_grid)}x{len(input_grid[0])}")
        print(f"- Output size: {len(output_grid)}x{len(output_grid[0])}")

        # Check if size changes
        if len(input_grid) != len(output_grid) or len(input_grid[0]) != len(output_grid[0]):
            print("- ⚠️ Grid size changes in transformation")
        else:
            print("- ✅ Grid size stays the same")

        # Count unique values
        input_values = set()
        output_values = set()

        for row in input_grid:
            input_values.update(row)
        for row in output_grid:
            output_values.update(row)

        print(f"- Input values: {sorted(input_values)}")
        print(f"- Output values: {sorted(output_values)}")

        # Check for new/removed values
        new_values = output_values - input_values
        removed_values = input_values - output_values

        if new_values:
            print(f"- 🆕 New values appear: {sorted(new_values)}")
        if removed_values:
            print(f"- 🗑️ Values removed: {sorted(removed_values)}")

def main():
    print("🔍 **ARC Challenge Instructions Viewer**")
    print("=" * 60)

    # Load challenges to show the first few (since solver picks in order)
    challenges_path = Path("data/arc-prize-2025/arc-agi_evaluation_challenges.json")

    if challenges_path.exists():
        with open(challenges_path) as f:
            challenges = json.load(f)

        task_ids = ["abc82100"]  # Current puzzle being solved
        print(f"🎯 Showing first 2 challenges (being processed by solver):")
        print(f"Task IDs: {task_ids}")

        for task_id in task_ids:
            puzzle = show_puzzle_data(task_id)
            if puzzle:
                analyze_pattern(puzzle)
            print("\n" + "="*60 + "\n")
    else:
        print("❌ Challenges file not found")

if __name__ == "__main__":
    main()