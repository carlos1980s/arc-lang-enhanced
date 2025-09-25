from src.configs.models import Model, RunConfig, Step

# Simple Grok-4 configuration for testing
grok4_simple_config = RunConfig(
    final_follow_model=Model.grok_4,
    final_follow_times=3,
    max_concurrent_tasks=15,
    steps=[
        Step(
            instruction_model=Model.grok_4,
            follow_model=Model.grok_4,
            times=5,  # Generate 5 instruction attempts
            timeout_secs=600,  # Longer timeout for standard grok-4
            include_base64=False,
            use_diffs=True,
        ),
    ],
)