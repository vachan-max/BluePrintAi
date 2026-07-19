"""
API Agent

Generates: REST API Design, Request Models, Response Models, Status Codes.

Reads planner_output, requirements_output, and database_output from
shared state.
"""

from app.graph.state import BlueprintState
from app.models.router import ModelRouter
from app.models.schemas import ApiOutput
from app.prompts.api_prompt import API_SYSTEM_PROMPT, API_USER_TEMPLATE
from app.utils.agent_runner import run_llm_agent

AGENT_NAME = "api"


def run_api(state: BlueprintState, router: ModelRouter | None = None) -> BlueprintState:
    planner_output = state["planner_output"] or {}
    requirements_output = state["requirements_output"] or {}
    database_output = state["database_output"] or {}

    user_prompt = API_USER_TEMPLATE.format(
        idea=state["idea"],
        project_type=planner_output.get("project_type", "Unknown"),
        detected_modules=planner_output.get("detected_modules", []),
        functional_requirements=requirements_output.get("functional_requirements", []),
        user_roles=requirements_output.get("user_roles", []),
        collections=database_output.get("collections", []),
    )

    return run_llm_agent(
        state=state,
        agent_name=AGENT_NAME,
        output_key="api_output",
        system_prompt=API_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema_cls=ApiOutput,
        router=router,
        detail_fn=lambda out: f"{len(out.endpoints)} endpoints",
    )