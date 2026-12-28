import json

from common import (
    AGENTS_DIR,
    load_json,
    save_json,
    load_scenario,
    load_datasets,
    ask_agent,
)

from models import ItineraryProposal


def run_itinerary(
    scenario,
    candidate,
    datasets,
    relaxes=(),
    feedback=None,
    previous_itinerary=None,
):
    destination = candidate["proposal"]["destination"]

    activity_catalog = [
        activity
        for activity in datasets["activities"]
        if activity["city"] == destination
    ]

    payload = {
        "scenario": scenario,
        "logistics_candidate": candidate,
        "activities": activity_catalog,
        "rules": datasets["rules"],
        "relaxes": list(relaxes),
        "revision_feedback": feedback,
        "previous_itinerary": previous_itinerary,
    }

    proposal, usage = ask_agent(
        "itinerary",
        payload,
        ItineraryProposal,
        max_tokens=8000,
    )

    return {
        "agent": "itinerary",
        "action": "revise" if feedback else "propose",
        "proposal": proposal,
        "usage": usage,
    }


if __name__ == "__main__":
    agent_dir = AGENTS_DIR / "itinerary"

    test_input = load_json(
        agent_dir / "test_input.json"
    )

    scenario = load_scenario(
        test_input["scenario_id"]
    )

    datasets = load_datasets()

    result = run_itinerary(
        scenario,
        test_input["candidate"],
        datasets,
        relaxes=test_input.get("relaxes", []),
    )

    save_json(
        agent_dir / "test_output.json",
        result,
    )

    print(json.dumps(
        result,
        indent=2,
        ensure_ascii=False,
    ))