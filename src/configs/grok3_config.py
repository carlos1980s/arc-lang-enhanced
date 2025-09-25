from src.configs.models import Model, RunConfig, Step

# Simple config using Grok-3 instead of Grok-4
grok3_config = RunConfig(
    final_follow_model=Model.grok_3,
    final_follow_times=2,
    max_concurrent_tasks=10,
    steps=[
        Step(
            instruction_model=Model.grok_3,
            follow_model=Model.grok_3,
            times=2,
            timeout_secs=300,
            include_base64=False,
            use_diffs=True,
        ),
        Step(
            instruction_model=Model.grok_3,
            follow_model=Model.grok_3,
            times=2,
            timeout_secs=300,
            include_base64=False,
            use_diffs=True,
        ),
    ],
)