"""
Architecture Agent

Generates: High-Level Architecture, Mermaid Diagram, Recommended Tech Stack,
Architecture Decision Log, Architecture Explanation.

Reads planner_output and requirements_output from shared state.
"""

from app.graph.state import BlueprintState
from app.models.router import ModelRouter
from app.models.schemas import ArchitectureOutput
from app.prompts.architecture_prompt import (
    ARCHITECTURE_SYSTEM_PROMPT,
    ARCHITECTURE_USER_TEMPLATE,
)
from app.utils.agent_runner import run_llm_agent

AGENT_NAME = "architecture"


def run_architecture(state: BlueprintState, router: ModelRouter | None = None) -> BlueprintState:
    planner_output = state["planner_output"] or {}
    requirements_output = state["requirements_output"] or {}

    user_prompt = ARCHITECTURE_USER_TEMPLATE.format(
        idea=state["idea"],
        project_type=planner_output.get("project_type", "Unknown"),
        detected_modules=planner_output.get("detected_modules", []),
        complexity=planner_output.get("complexity", "Unknown"),
        functional_requirements=requirements_output.get("functional_requirements", []),
        non_functional_requirements=requirements_output.get("non_functional_requirements", []),
    )

    return run_llm_agent(
        state=state,
        agent_name=AGENT_NAME,
        output_key="architecture_output",
        system_prompt=ARCHITECTURE_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema_cls=ArchitectureOutput,
        router=router,
        detail_fn=lambda out: f"stack={out.recommended_tech_stack}",
    )