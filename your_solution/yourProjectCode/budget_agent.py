from datetime import date
from decimal import Decimal

from common import (
    AGENTS_DIR,
    load_json,
    save_json,
    load_scenario,
    load_datasets,
    ask_agent,
)
from models import ReviewAdvice


def calculate_budget(scenario, plan, datasets, relaxes=()):
    allowed_relaxations = {
        "budget",
        "passport",
        "abroad_only",
        "everyone_travels",
    }

    relaxes = set(relaxes)

    if not relaxes <= allowed_relaxations:
        raise ValueError("Unknown constraint relaxation.")

    travelers = {
        traveler["id"]: traveler
        for traveler in scenario["travelers"]
    }

    traveler_ids = plan.get("traveler_ids", list(travelers))

    if (
        not traveler_ids
        or len(traveler_ids) != len(set(traveler_ids))
        or not set(traveler_ids) <= set(travelers)
    ):
        raise ValueError("Invalid traveler IDs.")

    if (
        set(traveler_ids) != set(travelers)
        and "everyone_travels" not in relaxes
    ):
        raise ValueError("Not all travelers are included.")

    transport = {
        item["id"]: item
        for item in datasets["transport"]
    }

    hotels = {
        item["id"]: item
        for item in datasets["hotels"]
    }

    activities = {
        item["id"]: item
        for item in datasets["activities"]
    }

    rules = datasets["rules"]
    destination = plan["destination"]

    categories = {
        "transport": Decimal("0"),
        "lodging": Decimal("0"),
        "activities": Decimal("0"),
        "documents": Decimal("0"),
        "local_transport": Decimal("0"),
    }

    per_traveler = {
        traveler_id: Decimal("0")
        for traveler_id in traveler_ids
    }

    def charge(category, amount_per_person, participants):
        if (
            not participants
            or len(participants) != len(set(participants))
            or not set(participants) <= set(traveler_ids)
        ):
            raise ValueError("Invalid participants.")

        amount = Decimal(str(amount_per_person))

        for traveler_id in participants:
            per_traveler[traveler_id] += amount
            categories[category] += amount

    # 1. Transportation
    for booking in plan["transport"]:
        item = transport[booking["transport_id"]]

        if item["city"] != destination:
            raise ValueError("Transport destination mismatch.")

        charge(
            "transport",
            item["price_pp"],
            booking["traveler_ids"],
        )

    # 2. Accommodation
    for booking in plan["lodging"]:
        hotel = hotels[booking["hotel_id"]]

        if hotel["city"] != destination:
            raise ValueError("Hotel destination mismatch.")

        check_in = date.fromisoformat(booking["check_in"])
        check_out = date.fromisoformat(booking["check_out"])

        nights = (check_out - check_in).days

        if nights <= 0:
            raise ValueError("Invalid hotel dates.")

        for room in booking["rooms"]:
            room_type = room["room_type"]
            occupants = room["traveler_ids"]

            if (
                not occupants
                or len(occupants) > rules["room_types"][room_type]
            ):
                raise ValueError("Invalid room occupancy.")

            nightly_price = Decimal(
                str(hotel["room_price_per_night"][room_type])
            )

            room_total = nightly_price * nights
            individual_cost = room_total / len(occupants)

            charge(
                "lodging",
                individual_cost,
                occupants,
            )

    # 3. Activities and meals
    for day in plan["days"]:
        for booking in day["items"]:
            activity = activities[booking["activity_id"]]

            if activity["city"] != destination:
                raise ValueError("Activity destination mismatch.")

            charge(
                "activities",
                activity["price_pp"],
                booking["traveler_ids"],
            )

    # 4. Entry documents
    document_assignments = set()

    for booking in plan["documents"]:
        doc_id = booking["doc_id"]
        document = rules["documents"][doc_id]

        for traveler_id in booking["traveler_ids"]:
            assignment = (doc_id, traveler_id)

            if assignment in document_assignments:
                raise ValueError("Duplicate document assignment.")

            document_assignments.add(assignment)

        charge(
            "documents",
            document["fee_pp_ils"],
            booking["traveler_ids"],
        )

    # 5. Local transportation
    start = date.fromisoformat(
        scenario["trip"]["start_date"]
    )

    end = date.fromisoformat(
        scenario["trip"]["end_date"]
    )

    number_of_days = (end - start).days + 1

    daily_cost = rules["destinations"][destination][
        "local_transport_pp_per_day"
    ]

    charge(
        "local_transport",
        Decimal(str(daily_cost)) * number_of_days,
        traveler_ids,
    )

    # 6. Budget validation
    total = sum(categories.values())

    group_limit = Decimal(
        str(scenario["group_budget_ils"])
    )

    remaining_group_budget = group_limit - total

    violations = []

    if total > group_limit:
        violations.append({
            "constraint": "group_budget",
            "limit": float(group_limit),
            "actual": float(total),
            "exceeded_by": float(total - group_limit),
        })

    remaining_personal_budget = {}

    for traveler_id, cost in per_traveler.items():
        limit = travelers[traveler_id].get(
            "personal_budget_ils"
        )

        if limit is None:
            continue

        limit = Decimal(str(limit))

        remaining_personal_budget[traveler_id] = float(
            limit - cost
        )

        if cost > limit:
            violations.append({
                "constraint": "personal_budget",
                "traveler_id": traveler_id,
                "limit": float(limit),
                "actual": float(cost),
                "exceeded_by": float(cost - limit),
            })

    blocking_violations = (
        [] if "budget" in relaxes else violations
    )

    return {
        "budget": {
            "total": float(total),
            "by_category": {
                key: float(value)
                for key, value in categories.items()
            },
        },
        "per_traveler": {
            key: float(value)
            for key, value in per_traveler.items()
        },
        "remaining_group_budget": float(
            remaining_group_budget
        ),
        "remaining_personal_budget": (
            remaining_personal_budget
        ),
        "violations": violations,
        "blocking_violations": blocking_violations,
    }


def run_budget(
    scenario,
    plan,
    datasets,
    relaxes=(),
    explain=True,
):
    report = calculate_budget(
        scenario,
        plan,
        datasets,
        relaxes,
    )

    action = (
        "veto"
        if report["blocking_violations"]
        else "approve"
    )

    advice = None
    usage = None

    if explain:
        payload = {
            "scenario": scenario,
            "plan": plan,
            "financial_report": report,
            "decision": action,
            "relaxes": list(relaxes),
            "catalog": {
                key: [
                    item for item in datasets[key]
                    if item["city"] == plan["destination"]
                ]
                for key in (
                    "transport",
                    "hotels",
                    "activities",
                )
            },
        }

        advice, usage = ask_agent(
            "budget",
            payload,
            ReviewAdvice,
            max_tokens=6000,
        )

    return {
        "agent": "budget",
        "action": action,
        "report": report,
        "advice": advice,
        "usage": usage,
    }


if __name__ == "__main__":
    agent_dir = AGENTS_DIR / "budget"

    test_input = load_json(
        agent_dir / "test_input.json"
    )

    scenario = load_scenario(
        test_input["scenario_id"]
    )

    datasets = load_datasets()

    result = run_budget(
        scenario,
        test_input["plan"],
        datasets,
        test_input.get("relaxes", []),
    )

    save_json(
        agent_dir / "test_output.json",
        result,
    )

    import json

    print(json.dumps(
        result,
        indent=2,
        ensure_ascii=False,
    ))