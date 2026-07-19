"""
Reviewer Agent

By the time the Reviewer runs, every content agent (Requirements/
Architecture/Database/API) has already had its own retry-or-continue
chance via the per-node routers in app/graph/routing.py. So the Reviewer
is NOT re-triggering retries here (that already happened, fail-fast, one
node at a time). Its job is final validation of the assembled report:

- Confirm every expected section is present
- Run a couple of cheap cross-agent consistency checks
- Produce a human-readable summary of any warnings
- Set the run's terminal status: "approved" or "partial"

This is deliberately rule-based rather than an LLM call for Phase 1 -
completeness/consistency checks here are structural (is a key missing?
does an endpoint reference a collection that doesn't exist?) and don't
need a model. If deeper semantic review is wanted later (e.g. "does this
architecture actually satisfy these non-functional requirements"), that
can be added as an optional LLM pass without changing this agent's
interface.
"""

from app.graph.state import BlueprintState
from app.utils.logging_helpers import log_started, log_completed

AGENT_NAME = "reviewer"

REQUIRED_SECTIONS = [
    "requirements_output",
    "architecture_output",
    "database_output",
    "api_output",
]


def run_reviewer(state: BlueprintState) -> BlueprintState:
    start_time = log_started(state, AGENT_NAME)

    issues: list[str] = []

    # 1. Completeness check - did every content agent produce output?
    # (If one is None here, it already exhausted its retries upstream and
    # the graph marked status="partial" before we ever got here.)
    missing = [section for section in REQUIRED_SECTIONS if not state.get(section)]
    for section in missing:
        agent = section.replace("_output", "")
        issues.append(f"Missing {section}: {agent} agent did not produce usable output after retries.")

    # 2. Cross-agent consistency checks (cheap, structural - not exhaustive)
    db_output = state.get("database_output") or {}
    api_output = state.get("api_output") or {}

    if db_output and api_output:
        collection_names = {c.get("name", "").lower() for c in db_output.get("collections", [])}
        endpoint_paths = [e.get("path", "") for e in api_output.get("endpoints", [])]

        # Heuristic: check whether any endpoint's first path segment (likely
        # resource name) has no matching collection at all. This is a soft
        # signal, not a hard failure - naming won't always match 1:1.
        referenced_but_missing = []
        for path in endpoint_paths:
            segments = [s for s in path.strip("/").split("/") if s and not s.startswith("{")]
            if not segments:
                continue
            resource = segments[-1] if len(segments) == 1 else segments[1] if len(segments) > 1 else segments[0]
            resource_singular = resource.rstrip("s")
            if collection_names and not any(
                resource_singular in name or name in resource for name in collection_names
            ):
                referenced_but_missing.append(path)

        if referenced_but_missing and len(referenced_but_missing) == len(endpoint_paths):
            # Only flag if NONE of the endpoints match any collection at all -
            # a total mismatch is a real signal; partial mismatch is normal
            # (e.g. auth endpoints with no matching collection).
            issues.append(
                "No API endpoint paths appear to correspond to any database collection - "
                "possible mismatch between API and Database agents."
            )

    approved = len(missing) == 0

    reviewer_output = {
        "approved": approved,
        "issues": issues,
        "summary": (
            "Report is complete and internally consistent."
            if approved and not issues
            else "Report approved with warnings." if approved
            else "Report incomplete - one or more sections missing after retries."
        ),
    }
    state["reviewer_output"] = reviewer_output

    # Final terminal status. If an earlier node already set "partial" (a
    # content agent exhausted its retries), keep that - don't overwrite a
    # known partial result with a falsely clean "approved".
    if state.get("status") != "partial":
        state["status"] = "approved" if approved else "partial"

    log_completed(
        state,
        AGENT_NAME,
        start_time,
        detail=f"approved={approved}, issues={len(issues)}",
    )

    return state