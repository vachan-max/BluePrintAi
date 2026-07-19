"""
Database Agent

Generates: MongoDB Collections, Relationships, Index Suggestions,
Database Explanation.

Reads planner_output, requirements_output, and architecture_output from
shared state.
"""

from app.graph.state import BlueprintState
from app.models.router import ModelRouter
from app.models.schemas import DatabaseOutput
from app.prompts.database_prompt import DATABASE_SYSTEM_PROMPT, DATABASE_USER_TEMPLATE
from app.utils.agent_runner import run_llm_agent

AGENT_NAME = "database"


def run_database(state: BlueprintState, router: ModelRouter | None = None) -> BlueprintState:
    planner_output = state["planner_output"] or {}
    requirements_output = state["requirements_output"] or {}
    architecture_output = state["architecture_output"] or {}

    user_prompt = DATABASE_USER_TEMPLATE.format(
        idea=state["idea"],
        project_type=planner_output.get("project_type", "Unknown"),
        detected_modules=planner_output.get("detected_modules", []),
        functional_requirements=requirements_output.get("functional_requirements", []),
        high_level_architecture=architecture_output.get("high_level_architecture", "Unknown"),
        recommended_tech_stack=architecture_output.get("recommended_tech_stack", {}),
    )

    return run_llm_agent(
        state=state,
        agent_name=AGENT_NAME,
        output_key="database_output",
        system_prompt=DATABASE_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema_cls=DatabaseOutput,
        router=router,
        detail_fn=lambda out: f"{len(out.collections)} collections",
    )