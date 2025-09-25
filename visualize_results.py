#!/usr/bin/env python3
"""Script to visualize ARC challenge grids and solver results"""

import json
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from pathlib import Path
import numpy as np

# ARC color palette (standard colors used in ARC challenges)
ARC_COLORS = [
    '#000000',  # 0: black
    '#0074D9',  # 1: blue
    '#FF4136',  # 2: red
    '#2ECC40',  # 3: green
    '#FFDC00',  # 4: yellow
    '#AAAAAA',  # 5: grey
    '#F012BE',  # 6: magenta
    '#FF851B',  # 7: orange
    '#7FDBFF',  # 8: sky
    '#870C25',  # 9: brown
]

def plot_grid(grid, title, ax):
    """Plot a single grid with proper ARC colors"""
    grid = np.array(grid)
    rows, cols = grid.shape

    # Create the plot
    ax.set_xlim(0, cols)
    ax.set_ylim(0, rows)
    ax.set_aspect('equal')
    ax.set_title(title, fontsize=10, fontweight='bold')

    # Plot each cell
    for i in range(rows):
        for j in range(cols):
            color_idx = grid[i, j]
            if 0 <= color_idx < len(ARC_COLORS):
                color = ARC_COLORS[color_idx]
            else:
                color = '#FFFFFF'  # white for unknown values

            # Draw the cell
            rect = patches.Rectangle((j, rows-1-i), 1, 1,
                                   linewidth=1, edgecolor='black',
                                   facecolor=color)
            ax.add_patch(rect)

            # Add the number in the center of each cell
            ax.text(j + 0.5, rows-1-i + 0.5, str(color_idx),
                   ha='center', va='center', fontsize=8,
                   color='white' if color_idx in [0, 1, 2, 9] else 'black')

    # Remove ticks
    ax.set_xticks([])
    ax.set_yticks([])

def visualize_challenge_and_results(task_id):
    """Visualize a specific challenge and its solver results"""

    # Load challenge data
    challenges_path = Path("data/arc-prize-2025/arc-agi_evaluation_challenges.json")
    if not challenges_path.exists():
        print(f"❌ Challenges file not found: {challenges_path}")
        return

    with open(challenges_path) as f:
        challenges = json.load(f)

    if task_id not in challenges:
        print(f"❌ Task {task_id} not found in challenges")
        return

    challenge = challenges[task_id]

    # Load solver results
    attempts_path = Path("attempts/arc-prize-2025/arc-agi_evaluation_attempts.json")
    solver_results = None
    if attempts_path.exists():
        with open(attempts_path) as f:
            attempts_data = json.load(f)
            solver_results = attempts_data.get(task_id)

    # Calculate how many subplots we need
    num_train = len(challenge['train'])
    num_test = len(challenge['test'])
    num_attempts = len(solver_results) if solver_results else 0

    # Each training example needs 2 plots (input + output)
    # Each test needs 1 plot (input) + up to 2 solver attempts
    cols = 4  # input, output, attempt1, attempt2
    rows = num_train + num_test

    fig, axes = plt.subplots(rows, cols, figsize=(16, 4*rows))
    if rows == 1:
        axes = axes.reshape(1, -1)

    current_row = 0

    # Plot training examples
    for i, example in enumerate(challenge['train']):
        # Training input
        plot_grid(example['input'], f"Train {i+1} Input", axes[current_row, 0])

        # Training output (ground truth)
        plot_grid(example['output'], f"Train {i+1} Output", axes[current_row, 1])

        # Clear unused cells
        axes[current_row, 2].axis('off')
        axes[current_row, 3].axis('off')

        current_row += 1

    # Plot test examples
    for i, test in enumerate(challenge['test']):
        # Test input
        plot_grid(test['input'], f"Test {i+1} Input", axes[current_row, 0])

        # Ground truth (if available)
        axes[current_row, 1].axis('off')
        axes[current_row, 1].text(0.5, 0.5, "Unknown\n(Test)",
                                ha='center', va='center', fontsize=12,
                                transform=axes[current_row, 1].transAxes)

        # Solver attempts
        if solver_results and i < len(solver_results):
            attempt_data = solver_results[i]

            # Attempt 1
            if 'attempt_1' in attempt_data:
                plot_grid(attempt_data['attempt_1'], f"Test {i+1} Attempt 1", axes[current_row, 2])
            else:
                axes[current_row, 2].axis('off')

            # Attempt 2
            if 'attempt_2' in attempt_data:
                plot_grid(attempt_data['attempt_2'], f"Test {i+1} Attempt 2", axes[current_row, 3])
            else:
                axes[current_row, 3].axis('off')
        else:
            axes[current_row, 2].axis('off')
            axes[current_row, 3].axis('off')
            axes[current_row, 2].text(0.5, 0.5, "No Solver\nResult",
                                    ha='center', va='center', fontsize=12,
                                    transform=axes[current_row, 2].transAxes)

        current_row += 1

    plt.suptitle(f"ARC Challenge {task_id} - Training Examples and Solver Results",
                fontsize=16, fontweight='bold')
    plt.tight_layout()

    # Save the visualization
    output_dir = Path("visualizations")
    output_dir.mkdir(exist_ok=True)
    output_path = output_dir / f"{task_id}_visualization.png"
    plt.savefig(output_path, dpi=150, bbox_inches='tight')

    print(f"✅ Visualization saved to: {output_path}")
    plt.close()  # Close the figure instead of showing it

def visualize_all_results():
    """Visualize all challenges that have solver results"""

    attempts_path = Path("attempts/arc-prize-2025/arc-agi_evaluation_attempts.json")
    if not attempts_path.exists():
        print("❌ No solver results found")
        return

    with open(attempts_path) as f:
        attempts_data = json.load(f)

    if not attempts_data:
        print("❌ No task results found in attempts file")
        return

    print(f"🎯 Found results for {len(attempts_data)} tasks:")
    for task_id in attempts_data.keys():
        print(f"  - {task_id}")

    # Visualize each task
    for task_id in attempts_data.keys():
        print(f"\n📊 Visualizing task: {task_id}")
        try:
            visualize_challenge_and_results(task_id)
        except Exception as e:
            print(f"❌ Error visualizing {task_id}: {e}")

def main():
    print("🎨 **ARC Challenge Visualizer**")
    print("=" * 50)

    # Check what results we have
    attempts_path = Path("attempts/arc-prize-2025/arc-agi_evaluation_attempts.json")
    if attempts_path.exists():
        with open(attempts_path) as f:
            attempts_data = json.load(f)

        if attempts_data:
            print(f"📊 Found solver results for tasks: {list(attempts_data.keys())}")
            print("🎨 Automatically visualizing all tasks...")
            visualize_all_results()
        else:
            print("❌ No solver results found yet")
    else:
        print("❌ No solver results file found")
        print("Run the solver first to generate results")

if __name__ == "__main__":
    main()