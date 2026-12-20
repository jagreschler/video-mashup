from video_mashup.value_objects.mashup_plan import MashupPlan


def batch_summary(*, count: int, pairs_dir: str) -> str:
    if count == 0:
        return "No pair plans written."
    noun = "pair plan" if count == 1 else "pair plans"
    return f"{count} {noun} written to {pairs_dir}"


def plan_summary(*, plan: MashupPlan) -> str:
    match_count, fallback_count = 0, 0
    for shot in plan.shots:
        transition = shot.transition_out
        if transition is None:
            continue
        if transition.type == "match":
            match_count = match_count + 1
        if transition.type == "fallback":
            fallback_count = fallback_count + 1
    return (
        f"{len(plan.shots)} shots, {plan.total_duration_seconds:.3f} seconds, "
        f"{match_count} match cuts, {fallback_count} fallback cuts\n"
        f"Saved {plan.output_path}"
    )
