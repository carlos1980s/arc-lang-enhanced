from src.configs.models import Model, RunConfig, Step

# Grok-4 Fast configuration - much more cost effective than Grok-4
grok4_fast_config = RunConfig(
    final_follow_model=Model.grok_4_fast_reasoning,
    final_follow_times=3,
    max_concurrent_tasks=15,
    steps=[
        Step(
            instruction_model=Model.grok_4_fast_reasoning,
            follow_model=Model.grok_4_fast_non_reasoning,  # Use non-reasoning for following
            times=5,  # Increased to 5 instruction attempts
            timeout_secs=300,
            include_base64=False,
            use_diffs=True,
        ),
    ],
)