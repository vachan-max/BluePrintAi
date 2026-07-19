"""
Planner Agent (Master)

Responsibilities:
- Understand the user idea
- Detect project type and required modules
- Set the execution plan (fixed order for Phase 1)
- Initialize planner_output in shared state

Does NOT generate report content - that's Requirements/Architecture/
Database/API. Does NOT select models for other agents - that's the
Model Router's job, driven by AGENT_MODEL_MAP, not by the Planner.
"""

from pydantic import ValidationError

from app.graph.state import BlueprintState
from app.models.router import ModelRouter
from app.models.schemas import PlannerOutput
from app.prompts.planner_prompt import PLANNER_SYSTEM_PROMPT, PLANNER_USER_TEMPLATE
from app.utils.json_parser import extract_json, LLMJsonParseError
from app.utils.logging_helpers import log_started, log_completed, log_failed

AGENT_NAME = "planner"

# Fixed for Phase 1 - matches the LangGraph flow diagram exactly.
# Kept as a constant (not hardcoded inline) so Milestone 6's graph builder
# has one clear place to read the canonical agent order from.
FIXED_EXECUTION_PLAN = ["requirements", "architecture", "database", "api", "reviewer"]


def run_planner(state: BlueprintState, router: ModelRouter | None = None) -> BlueprintState:
    router = router or ModelRouter()
    start_time = log_started(state, AGENT_NAME)

    try:
        model = router.get_model(AGENT_NAME)

        messages = [
            ("system", PLANNER_SYSTEM_PROMPT),
            ("user", PLANNER_USER_TEMPLATE.format(idea=state["idea"])),
        ]
        response = model.invoke(messages)
        raw_json = extract_json(response.content)

        # Force the execution plan to the fixed Phase 1 order regardless of
        # what the LLM returned - the LLM's job is classification, not
        # deciding graph topology.
        raw_json["execution_plan"] = FIXED_EXECUTION_PLAN

        validated = PlannerOutput(**raw_json)
        state["planner_output"] = validated.model_dump()

        log_completed(
            state,
            AGENT_NAME,
            start_time,
            detail=f"project_type={validated.project_type}, complexity={validated.complexity}",
        )

    except (LLMJsonParseError, ValidationError) as e:
        log_failed(state, AGENT_NAME, start_time, error=str(e))
        state["error"] = f"Planner failed: {e}"
        # NOTE: status is deliberately left alone here - see app/graph/routing.py.
        # Planner has its own router that decides whether to retry or abort.

    return state