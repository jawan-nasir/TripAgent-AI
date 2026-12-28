import json
import re
import importlib.util

from copy import deepcopy
from datetime import date, timedelta
from math import isclose

from common import (
    DATA_DIR,
    AGENTS_DIR,
    load_json,
    save_json,
    load_scenario,
    load_datasets,
    ask_agent,
)

from models import ReviewAdvice


# Load the official validator without modifying it.
validator_path = (
    DATA_DIR / "selfValidationTool" / "validate.py"
)

spec = importlib.util.spec_from_file_location(
    "quest_validator",
    validator_path,
)

validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)


def additional_checks(scenario, plan, datasets):
    failures = []

    required_fields = [
        "scenario_id",
        "status",
        "destination",
        "traveler_ids",
        "transport",
        "lodging",
        "days",
        "documents",
        "budget",
        "tradeoffs",
    ]

    for field in required_fields:
        if field not in plan:
            failures.append(f"Missing field: {field}")

    if failures:
        return failures

    if plan["scenario_id"] != scenario["scenario_id"]:
        failures.append("Incorrect scenario ID.")

    if plan["status"] != "feasible":
        failures.append("Expected a feasible candidate.")

    ids = plan["traveler_ids"]

    if not ids or len(ids) != len(set(ids)):
        failures.append("Invalid or duplicate travelers.")

    def check_participants(participants, context):
        if not participants:
            failures.append(
                f"{context}: empty participant list."
            )

        if len(participants) != len(set(participants)):
            failures.append(
                f"{context}: duplicate participants."
            )

        if not set(participants) <= set(ids):
            failures.append(
                f"{context}: unknown participants."
            )

    start = date.fromisoformat(
        scenario["trip"]["start_date"]
    )

    end = date.fromisoformat(
        scenario["trip"]["end_date"]
    )

    expected_dates = [
        (start + timedelta(days=i)).isoformat()
        for i in range((end - start).days + 1)
    ]

    actual_dates = [
        day["date"]
        for day in plan["days"]
    ]

    if sorted(actual_dates) != expected_dates:
        failures.append(
            "Daily schedule must contain every trip date exactly once."
        )

    for booking in plan["transport"]:
        check_participants(
            booking["traveler_ids"],
            booking["transport_id"],
        )

    for booking in plan["lodging"]:
        check_in = date.fromisoformat(
            booking["check_in"]
        )

        check_out = date.fromisoformat(
            booking["check_out"]
        )

        if not start <= check_in < check_out <= end:
            failures.append(
                "Accommodation dates outside trip."
            )

        for room in booking["rooms"]:
            check_participants(
                room["traveler_ids"],
                booking["hotel_id"],
            )

    allowed_documents = set(
        datasets["rules"]["destinations"][
            plan["destination"]
        ]["documents"]
    )

    seen_documents = set()

    for document in plan["documents"]:
        doc_id = document["doc_id"]

        if doc_id not in allowed_documents:
            failures.append(
                f"Unexpected document: {doc_id}"
            )

        check_participants(
            document["traveler_ids"],
            doc_id,
        )

        for traveler_id in document["traveler_ids"]:
            assignment = (doc_id, traveler_id)

            if assignment in seen_documents:
                failures.append(
                    f"Duplicate document: {assignment}"
                )

            seen_documents.add(assignment)

    for day in plan["days"]:
        for item in day["items"]:
            activity_id = item["activity_id"]

            check_participants(
                item["traveler_ids"],
                activity_id,
            )

            time_pattern = r"(?:[01]\d|2[0-3]):[0-5]\d"

            valid_start = re.fullmatch(
                time_pattern,
                item["start"],
            )

            valid_end = re.fullmatch(
                time_pattern,
                item["end"],
            )

            if not valid_start or not valid_end:
                failures.append(
                    f"{activity_id}: invalid time format."
                )

            elif item["start"] >= item["end"]:
                failures.append(
                    f"{activity_id}: invalid time interval."
                )

            # Special restriction stated in the catalog notes.
            if (
                activity_id == "A-ETH-02"
                and item["start"] != "08:00"
            ):
                failures.append(
                    "A-ETH-02: jeep tour must start at 08:00."
                )

    for tradeoff in plan["tradeoffs"]:
        for field in ("issue", "decision", "reason"):
            if not str(tradeoff.get(field, "")).strip():
                failures.append(
                    f"Tradeoff missing {field}."
                )

    return failures


def validate_plan(scenario, plan, datasets, relaxes=()):
    failures = []
    warnings = []
    computed_budget = None

    allowed_relaxations = {
        "budget",
        "passport",
        "abroad_only",
        "everyone_travels",
    }

    if not set(relaxes) <= allowed_relaxations:
        raise ValueError("Unauthorized constraint relaxation.")

    # The official validator modifies the supplied plan.
    # Use a copy to preserve the original.
    candidate = deepcopy(plan)
    candidate["_relax"] = list(relaxes)

    try:
        failures.extend(
            additional_checks(
                scenario,
                candidate,
                datasets,
            )
        )

        world = validator.World(
            str(DATA_DIR / "data")
        )

        # Independent official validation
        validator.compute(
            world,
            scenario,
            candidate,
            failures,
        )

        if "_computed" in candidate:
            computed_budget = candidate["_computed"]

            # Stricter budget verification
            reported_budget = candidate["budget"]

            if not isclose(
                reported_budget["total"],
                computed_budget["total"],
                abs_tol=0.001,
            ):
                failures.append(
                    "Reported budget total is incorrect."
                )

            reported_categories = reported_budget.get(
                "by_category", {}
            )

            for category, expected in (
                computed_budget["by_category"].items()
            ):
                actual = reported_categories.get(category)

                if actual is None or not isclose(
                    actual,
                    expected,
                    abs_tol=0.001,
                ):
                    failures.append(
                        f"Incorrect budget category: {category}"
                    )

        warnings.extend(
            validator.soft_checks(
                world,
                scenario,
                candidate,
            )
        )

    except (KeyError, ValueError, TypeError) as error:
        failures.append(
            f"Invalid plan structure: {error}"
        )

    return {
        "passed": not failures,
        "failures": failures,
        "warnings": warnings,
        "computed_budget": computed_budget,
    }


def run_compliance(
    scenario,
    plan,
    datasets,
    relaxes=(),
    explain=True,
):
    report = validate_plan(
        scenario,
        plan,
        datasets,
        relaxes,
    )

    action = "approve" if report["passed"] else "veto"

    advice = None
    usage = None

    if explain:
        destination = plan.get("destination")

        payload = {
            "scenario": scenario,
            "plan": plan,
            "validation_report": report,
            "decision": action,
            "relaxes": list(relaxes),
            "rules": datasets["rules"],
            "catalog": {
                key: [
                    item
                    for item in datasets[key]
                    if item["city"] == destination
                ]
                for key in (
                    "transport",
                    "hotels",
                    "activities",
                )
            },
        }

        advice, usage = ask_agent(
            "compliance",
            payload,
            ReviewAdvice,
            max_tokens=6000,
        )

    return {
        "agent": "compliance",
        "action": action,
        "report": report,
        "advice": advice,
        "usage": usage,
    }


if __name__ == "__main__":
    agent_dir = AGENTS_DIR / "compliance"

    test_input = load_json(
        agent_dir / "test_input.json"
    )

    scenario = load_scenario(
        test_input["scenario_id"]
    )

    datasets = load_datasets()

    result = run_compliance(
        scenario,
        test_input["plan"],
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