# ARC Lang Solver - LLM Prompts Overview

## 1. Initial Instruction Generation Prompt (`INTUITIVE_PROMPT`)
**Location:** `src/main.py:65-81`

```
You are participating in a puzzle solving competition. You are an expert at solving puzzles.

Find the common pattern that transforms each input grid into its corresponding output grid, based on the training examples below.

Your task is to write clear instructions that describe this transformation pattern. These instructions must:
- Apply consistently to ALL training examples (the same rule works for every input→output pair)
- Be general enough to work on new test cases
- Be intuitive and easy to understand
- Describe the pattern without referencing specific example numbers or positions

The transformation pattern should be simple and logical - these puzzles are designed to have elegant, intuitive solutions that humans can readily grasp.

Write your instructions as a clear, step-by-step process that someone could follow to transform any input grid into the correct output grid.

Here are the training examples and test input grids:
```

## 2. Instruction Following Prompt (`AGENT_FOLLOW_INSTRUCTIONS_PROMPT`)
**Location:** `src/main.py:84-95`

```
You are an expert puzzle solver in a competition.

You will receive:
1. Step-by-step instructions for transforming input grids into output grids
2. Training examples showing these instructions applied correctly
3. A test input grid to solve

Your task: Apply the given instructions precisely to transform the test input grid into its output grid.

The training examples demonstrate how the instructions work - use them to understand the pattern, then follow the exact same process for the test input.
```

## 3. Perfect Execution Prompt (`PERFECT_PROMPT`)
**Location:** `src/main.py:248-252`

```
These instructions are a guide to help you get the correct output grid.
If you think there is an error with the instructions that would cause you to get the wrong output grid, ignore that part of the instructions.
What is most important is that you get the exact correct output grid given the general pattern you observe.
```

## 4. Revision Prompt (`REVISION_PROMPT`)
**Location:** `src/run.py:59-70`

```
Your previous instructions were applied to the training input grids, but they did not produce the correct output grids.

Below you'll see what outputs were generated when following your instructions. Compare these incorrect outputs with the correct outputs to identify where your instructions went wrong.

Based on this feedback, provide updated instructions that correctly describe the transformation pattern. Your revised instructions must:
- Fix the specific errors you observe
- Still work correctly for ALL training examples
- Remain clear, intuitive, and general

Analyze the differences between the incorrect outputs and the correct outputs to understand the true pattern, then write improved instructions.
```

## 5. Synthesis/Pooling Prompt (`SYNTHESIS_PROMPT`)
**Location:** `src/run.py:430-449`

```
Multiple expert puzzle solvers have attempted to describe the transformation pattern for these grids. Each attempt captured some aspects correctly but failed in other ways.

Below you'll find:
- Each set of proposed instructions
- The outputs produced when following those instructions
- How those outputs differ from the correct answers

Your task is to analyze why each approach partially failed and synthesize a complete, correct set of instructions.

By examining multiple flawed attempts, you can:
- Identify what each approach got right
- Understand what each approach missed
- Recognize common misconceptions about the pattern
- Build comprehensive instructions that avoid all these pitfalls

Study the patterns of success and failure across all attempts, then write instructions that correctly describe the complete transformation rule that works for ALL training examples.

Your final instructions should be clear, intuitive, and capture the true underlying pattern.
```

## Response Structures (Pydantic Models)

### InstructionsResponse
**Purpose:** Initial instruction generation
```python
class InstructionsResponse(BaseModel):
    instructions: str  # Step by step instructions for transforming grids
```

### ReviseInstructionsResponse
**Purpose:** Revised instructions after seeing failures
```python
class ReviseInstructionsResponse(BaseModel):
    reasoning_for_why_old_instructions_are_wrong: str
    revised_instructions: str
```

### GridResponse
**Purpose:** Actual grid output when following instructions
```python
class GridResponse(BaseModel):
    grid: list[list[int]]  # The transformed output grid
```

## Prompt Flow

1. **Step 1:** Generate initial instructions using `INTUITIVE_PROMPT` with training examples
2. **Step 2:** Test instructions by having model follow them (`AGENT_FOLLOW_INSTRUCTIONS_PROMPT`)
3. **Step 3:** Score results and identify failures
4. **Step 4 (if revision):** Show failed attempts and request fixes using `REVISION_PROMPT`
5. **Step 5 (if pooling):** Show multiple attempts and synthesize using `SYNTHESIS_PROMPT`
6. **Final:** Apply best instructions to test grids with `PERFECT_PROMPT` for flexibility

## Key Features

- **Iterative refinement:** Instructions are tested, scored, and revised multiple times
- **Leave-one-out validation:** Instructions tested on all training examples
- **Diff notation:** Shows differences between expected and actual outputs
- **Multiple strategies:**
  - Direct revision (fix your own instructions)
  - Pooling (synthesize from multiple attempts)
- **Flexibility in final execution:** `PERFECT_PROMPT` allows model to override bad instructions