import json
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from pathlib import Path
import numpy as np

# Color mapping for ARC values
COLOR_MAP = {
    0: '#000000',  # Black
    1: '#0074D9',  # Blue
    2: '#FF4136',  # Red
    3: '#2ECC40',  # Green
    4: '#FFDC00',  # Yellow
    5: '#AAAAAA',  # Gray
    6: '#F012BE',  # Magenta
    7: '#FF851B',  # Orange
    8: '#7FDBFF',  # Aqua
    9: '#870C25'   # Maroon
}

def create_grid_display(grid, title, ax):
    """Create a visual display of a grid"""
    if not grid:
        ax.text(0.5, 0.5, 'No Grid Data', ha='center', va='center', transform=ax.transAxes)
        ax.set_title(title)
        return

    rows, cols = len(grid), len(grid[0])

    # Create the grid visualization
    for i in range(rows):
        for j in range(cols):
            color = COLOR_MAP.get(grid[i][j], '#FFFFFF')
            rect = patches.Rectangle((j, rows-1-i), 1, 1,
                                   linewidth=0.5, edgecolor='black',
                                   facecolor=color)
            ax.add_patch(rect)

            # Add text label for the value
            ax.text(j+0.5, rows-1-i+0.5, str(grid[i][j]),
                   ha='center', va='center', fontsize=6,
                   color='white' if grid[i][j] in [0, 1, 9] else 'black')

    ax.set_xlim(0, cols)
    ax.set_ylim(0, rows)
    ax.set_aspect('equal')
    ax.set_title(title, fontsize=12, fontweight='bold')
    ax.set_xticks([])
    ax.set_yticks([])

def create_side_by_side_visualization():
    """Create a side-by-side comparison visualization"""

    # Load the model comparison results
    comparison_file = Path("/Users/carlosmarinronco/arc-lang-public/injected_instruction_results/135a2760_model_comparison.json")

    if not comparison_file.exists():
        print("❌ Model comparison file not found!")
        return

    with open(comparison_file) as f:
        comparison_data = json.load(f)

    # Load challenge data for the expected solution
    challenges_path = Path("/Users/carlosmarinronco/arc-lang-public/data/arc-prize-2025/arc-agi_evaluation_challenges.json")
    solutions_path = Path("/Users/carlosmarinronco/arc-lang-public/data/arc-prize-2025/arc-agi_evaluation_solutions.json")

    with open(challenges_path) as f:
        challenges = json.load(f)
    with open(solutions_path) as f:
        solutions = json.load(f)

    task_id = "135a2760"
    test_input = challenges[task_id]['test'][0]['input']
    expected_solution = solutions[task_id][0]

    # Get model results
    gpt5_result = comparison_data['model_results'].get('GPT-5', {})
    grok_result = comparison_data['model_results'].get('Grok-4-Fast', {})

    # Create figure with subplots
    fig = plt.figure(figsize=(20, 12))

    # Title for the entire figure
    fig.suptitle('ARC Challenge 135a2760 - GPT-5 vs Grok-4-Fast Comparison',
                 fontsize=16, fontweight='bold', y=0.95)

    # Create a 2x3 grid of subplots
    gs = fig.add_gridspec(2, 3, height_ratios=[1, 1], width_ratios=[1, 1, 1],
                         hspace=0.3, wspace=0.2)

    # Test Input (shared)
    ax_input = fig.add_subplot(gs[0, 0])
    create_grid_display(test_input, "Test Input\n(What both models had to solve)", ax_input)

    # Expected Solution (shared)
    ax_expected = fig.add_subplot(gs[0, 1])
    create_grid_display(expected_solution, "Expected Solution\n(Ground Truth)", ax_expected)

    # Performance Summary
    ax_summary = fig.add_subplot(gs[0, 2])
    ax_summary.axis('off')

    summary_text = f"""PERFORMANCE SUMMARY

🥇 GPT-5
• Accuracy: {gpt5_result.get('accuracy', 0):.2f}%
• Errors: {gpt5_result.get('error_count', 0)}
• Time: ~30 minutes

🥈 Grok-4-Fast
• Accuracy: {grok_result.get('accuracy', 0):.2f}%
• Errors: {grok_result.get('error_count', 0)}
• Time: ~1 minute

GAP: {gpt5_result.get('accuracy', 0) - grok_result.get('accuracy', 0):.2f}%
Speed Trade-off: 30x slower for 0.7% gain"""

    ax_summary.text(0.1, 0.5, summary_text, fontsize=10, va='center',
                   bbox=dict(boxstyle="round,pad=0.3", facecolor="lightgray", alpha=0.7))

    # GPT-5 Result
    ax_gpt5 = fig.add_subplot(gs[1, 0])
    gpt5_grid = gpt5_result.get('output_grid', [])
    create_grid_display(gpt5_grid,
                       f"GPT-5 Result\nAccuracy: {gpt5_result.get('accuracy', 0):.2f}% ({gpt5_result.get('error_count', 0)} errors)",
                       ax_gpt5)

    # Grok-4-Fast Result
    ax_grok = fig.add_subplot(gs[1, 1])
    grok_grid = grok_result.get('output_grid', [])
    create_grid_display(grok_grid,
                       f"Grok-4-Fast Result\nAccuracy: {grok_result.get('accuracy', 0):.2f}% ({grok_result.get('error_count', 0)} errors)",
                       ax_grok)

    # Error Analysis
    ax_errors = fig.add_subplot(gs[1, 2])
    ax_errors.axis('off')

    # Analyze common and unique errors
    gpt5_errors = {(e['position'][0], e['position'][1]): (e['expected'], e['actual'])
                   for e in gpt5_result.get('errors', [])}
    grok_errors = {(e['position'][0], e['position'][1]): (e['expected'], e['actual'])
                   for e in grok_result.get('errors', [])}

    common_errors = set(gpt5_errors.keys()) & set(grok_errors.keys())
    gpt5_unique = set(gpt5_errors.keys()) - set(grok_errors.keys())
    grok_unique = set(grok_errors.keys()) - set(gpt5_errors.keys())

    error_text = f"""ERROR ANALYSIS

🔍 COMMON ERRORS ({len(common_errors)}):
Both models struggle with same positions

📍 Top common error locations:"""

    for i, pos in enumerate(list(common_errors)[:3]):
        exp, act = gpt5_errors[pos]
        error_text += f"\n  • Position {pos}: Expected {exp}, both got {act}"

    error_text += f"""

🔸 GPT-5 UNIQUE ERRORS ({len(gpt5_unique)}):
Better pattern preservation overall

🔹 GROK UNIQUE ERRORS ({len(grok_unique)}):
More value substitution errors

🎯 INSIGHT:
Both models struggle with structural
vs pattern value distinction"""

    ax_errors.text(0.1, 0.5, error_text, fontsize=9, va='center',
                  bbox=dict(boxstyle="round,pad=0.3", facecolor="lightblue", alpha=0.7))

    # Save the visualization
    output_path = Path("/Users/carlosmarinronco/arc-lang-public/visualizations/gpt5_vs_grok_comparison.png")
    output_path.parent.mkdir(exist_ok=True)

    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    print(f"✅ Side-by-side comparison saved to: {output_path}")

    # Also update the attempts file with both results for separate visualizations
    attempts_gpt5 = {
        "135a2760": [{
            "attempt_1": gpt5_grid,
            "attempt_2": gpt5_grid
        }]
    }

    attempts_grok = {
        "135a2760": [{
            "attempt_1": grok_grid,
            "attempt_2": grok_grid
        }]
    }

    # Save separate attempt files
    attempts_dir = Path("/Users/carlosmarinronco/arc-lang-public/attempts/arc-prize-2025")
    attempts_dir.mkdir(parents=True, exist_ok=True)

    with open(attempts_dir / "gpt5_attempts.json", 'w') as f:
        json.dump(attempts_gpt5, f)

    with open(attempts_dir / "grok_attempts.json", 'w') as f:
        json.dump(attempts_grok, f)

    print("📊 Separate model attempt files created for individual visualizations")

    return output_path

if __name__ == "__main__":
    create_side_by_side_visualization()