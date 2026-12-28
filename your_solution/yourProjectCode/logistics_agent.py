import json

from common import (
    AGENTS_DIR,
    AgentExecutionError,
    ask_agent,
    load_json,
    load_scenario,
    load_datasets,
    save_json
)

from models import LogisticsChoice
from logistics_tools import enumerate_candidates


def run_logistics(
    scenario,
    datasets,
    relaxes=(),
    traveler_ids=None,
    feedback=None,
    excluded_candidates=()
):
    candidates, diagnostics = enumerate_candidates(
        scenario,
        datasets,
        relaxes,
        traveler_ids
    )

    candidates = [
        c for c in candidates
        if c["candidate_id"] not in excluded_candidates
    ]

    # Stop without calling Claude if no candidate exists
    if not candidates:
        return {
            "agent": "logistics",
            "action": "veto",
            "reason": "No eligible logistics candidate available.",
            "candidate": None,
            "diagnostics": diagnostics,
            "usage": None
        }

    payload = {
        "scenario": scenario,
        "relaxes": list(relaxes),
        "candidates": candidates,
        "hotels": datasets["hotels"],
        "transport": datasets["transport"],
        "revision_feedback": feedback
    }

    choice, usage = ask_agent(
        agent_name="logistics",
        payload=payload,
        output_model=LogisticsChoice,
        max_tokens=6000
    )

    selected = next(
        (
            c for c in candidates
            if c["candidate_id"] == choice["candidate_id"]
        ),
        None
    )

    # Never accept an invented candidate
    if selected is None:
        raise AgentExecutionError(
            "Logistics Agent selected an unknown candidate."
        )

    return {
        "agent": "logistics",
        "action": "propose",
        "reason": choice["reason"],
        "candidate": selected,
        "diagnostics": diagnostics,
        "usage": usage
    }


if __name__ == "__main__":
    agent_dir = AGENTS_DIR / "logistics"

    test_input = load_json(agent_dir / "test_input.json")

    scenario = load_scenario(test_input["scenario_id"])
    datasets = load_datasets()

    result = run_logistics(
        scenario=scenario,
        datasets=datasets,
        relaxes=test_input.get("relaxes", []),
        traveler_ids=test_input.get("traveler_ids")
    )

    save_json(
        agent_dir / "test_output.json",
        result
    )

    print(json.dumps(result, indent=2, ensure_ascii=False))