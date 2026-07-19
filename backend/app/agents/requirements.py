"""
Requirements Agent

Generates: Executive Summary, Functional Requirements, Non-functional
Requirements, User Roles, User Stories.

Reads planner_output from shared state (never receives it as a direct
argument from the Planner - everything flows through BlueprintState).
"""

from app.graph.state import BlueprintState
from app.models.router import ModelRouter
from app.models.schemas import RequirementsOutput
from app.prompts.requirements_prompt import (
    REQUIREMENTS_SYSTEM_PROMPT,
    REQUIREMENTS_USER_TEMPLATE,
)
from app.utils.agent_runner import run_llm_agent

AGENT_NAME = "requirements"


def run_requirements(state: BlueprintState, router: ModelRouter | None = None) -> BlueprintState:
    planner_output = state["planner_output"] or {}

    user_prompt = REQUIREMENTS_USER_TEMPLATE.format(
        idea=state["idea"],
        project_type=planner_output.get("project_type", "Unknown"),
        detected_modules=planner_output.get("detected_modules", []),
        complexity=planner_output.get("complexity", "Unknown"),
    )

    return run_llm_agent(
        state=state,
        agent_name=AGENT_NAME,
        output_key="requirements_output",
        system_prompt=REQUIREMENTS_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema_cls=RequirementsOutput,
        router=router,
        detail_fn=lambda out: f"{len(out.functional_requirements)} functional reqs, {len(out.user_stories)} user stories",
    )