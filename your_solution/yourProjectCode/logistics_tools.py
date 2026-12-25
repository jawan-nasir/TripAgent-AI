from calendar import monthrange
from datetime import date
from itertools import product
from collections import defaultdict

from common import load_scenario, load_datasets


WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

RELAXATIONS = {
    "budget",
    "passport",
    "abroad_only",
    "everyone_travels"
}


def add_months(day, months):
    year = day.year + (day.month - 1 + months) // 12
    month = (day.month - 1 + months) % 12 + 1

    return date(
        year,
        month,
        min(day.day, monthrange(year, month)[1])
    )


def room_partitions(ids):
    if not ids:
        yield ()
        return

    first, *rest = ids

    # Assign the traveler to a single room
    for tail in room_partitions(rest):
        yield ((first,),) + tail

    # Pair the traveler with another traveler
    for index, other in enumerate(rest):
        remaining = rest[:index] + rest[index + 1:]

        for tail in room_partitions(remaining):
            yield ((first, other),) + tail


def time_minutes(value):
    hours, minutes = map(int, value.split(":"))
    return hours * 60 + minutes


def format_time(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def enumerate_candidates(
    scenario, datasets, relaxes=(), traveler_ids=None
):
    relaxed = set(relaxes)

    if not relaxed <= RELAXATIONS:
        raise ValueError("Unknown relaxation.")

    travelers = {
        t["id"]: t for t in scenario["travelers"]
    }

    ids = (
        list(travelers)
        if traveler_ids is None
        else list(traveler_ids)
    )

    if (
        not ids
        or len(ids) != len(set(ids))
        or not set(ids) <= travelers.keys()
    ):
        raise ValueError("Invalid traveler selection.")

    if (
        set(ids) != set(travelers)
        and "everyone_travels" not in relaxed
    ):
        raise ValueError("All travelers must participate.")

    start = date.fromisoformat(
        scenario["trip"]["start_date"]
    )
    end = date.fromisoformat(
        scenario["trip"]["end_date"]
    )

    nights = (end - start).days
    rules = datasets["rules"]
    cap = scenario["group_budget_ils"]

    personal_caps = {
        i: travelers[i]["personal_budget_ils"]
        for i in ids
    }

    best = {}
    diagnostics = {}

    for dest in scenario["destinations_allowed"]:
        info = rules["destinations"][dest]

        # Check destination restrictions
        if (
            scenario["abroad_only"]
            and not info["abroad"]
            and "abroad_only" not in relaxed
        ):
            diagnostics[dest] = {
                "reason": "Domestic destination is prohibited."
            }
            continue

        # Check passport requirements
        passport = info["passport"]

        if passport and "passport" not in relaxed:
            required = (
                add_months(
                    end,
                    passport["min_validity_months_after_departure"]
                )
                if passport["type"] == "schengen"
                else end
            )

            blocked = [
                i for i in ids
                if date.fromisoformat(
                    travelers[i]["passport_expires"]
                ) < required
            ]

            if blocked:
                diagnostics[dest] = {
                    "reason": "Passport validity",
                    "travelers": blocked,
                    "required_until": str(required)
                }
                continue

        # Find available transportation
        available = [
            t for t in datasets["transport"]
            if t["city"] == dest
        ]

        outs = [
            t for t in available
            if t["direction"] == "outbound"
            and WEEKDAYS[start.weekday()] in t["days"]
        ]

        backs = [
            t for t in available
            if t["direction"] == "return"
            and WEEKDAYS[end.weekday()] in t["days"]
        ]

        hotels = [
            h for h in datasets["hotels"]
            if h["city"] == dest
        ]

        docs = [
            {"doc_id": d, "traveler_ids": ids}
            for d in info["documents"]
        ]

        per_person = sum(
            rules["documents"][d]["fee_pp_ils"]
            for d in info["documents"]
        )

        per_person += (
            info["local_transport_pp_per_day"] * (nights + 1)
        )

        minimum = None
        feasible = 0

        # Generate all single and double room partitions
        for rooms in room_partitions(ids):
            choices = []

            for occupants in rooms:
                rt = (
                    "single" if len(occupants) == 1 else "double"
                )

                # Only accessible hotels
                choices.append([
                    h for h in hotels
                    if rt in h["room_price_per_night"]
                    and all(
                        travelers[i]["max_steps"] is None
                        or h["steps"] <= travelers[i]["max_steps"]
                        for i in occupants
                    )
                ])

            # Generate hotel combinations
            for assigned in product(*choices):
                stays = defaultdict(list)
                room_cost = dict.fromkeys(ids, 0.0)
                quiet = "noa" not in ids

                for occupants, hotel in zip(rooms, assigned):
                    rt = (
                        "single"
                        if len(occupants) == 1
                        else "double"
                    )

                    stays[hotel["id"]].append({
                        "room_type": rt,
                        "traveler_ids": list(occupants)
                    })

                    price = (
                        nights * hotel["room_price_per_night"][rt]
                    )

                    for i in occupants:
                        room_cost[i] = price / len(occupants)

                    if "noa" in occupants:
                        quiet = hotel["quiet"]

                # Combine accommodation with transport
                for outbound, inbound in product(outs, backs):
                    costs = {
                        i: room_cost[i] + per_person
                        + outbound["price_pp"]
                        + inbound["price_pp"]
                        for i in ids
                    }

                    total = sum(costs.values())

                    minimum = (
                        total if minimum is None
                        else min(minimum, total)
                    )

                    margins = {
                        i: personal_caps[i] - costs[i]
                        for i in ids
                        if personal_caps[i] is not None
                    }

                    # Reject budget violations
                    if "budget" not in relaxed and (
                        total > cap
                        or any(v < 0 for v in margins.values())
                    ):
                        continue

                    feasible += 1

                    # Keep the cheapest candidate in each group
                    key = (
                        dest,
                        outbound["id"],
                        inbound["id"],
                        quiet
                    )

                    score = (
                        total,
                        -min(margins.values(), default=0)
                    )

                    if key in best and best[key][0] <= score:
                        continue

                    buffer = (
                        rules["timing"]["flight_checkin_buffer_min"]
                        if inbound["mode"] == "flight"
                        else rules["timing"]["bus_buffer_min"]
                    )

                    proposal = {
                        "destination": dest,
                        "traveler_ids": ids,
                        "transport": [
                            {
                                "transport_id": outbound["id"],
                                "date": str(start),
                                "traveler_ids": ids
                            },
                            {
                                "transport_id": inbound["id"],
                                "date": str(end),
                                "traveler_ids": ids
                            }
                        ],
                        "lodging": [
                            {
                                "hotel_id": hotel_id,
                                "check_in": str(start),
                                "check_out": str(end),
                                "rooms": booked
                            }
                            for hotel_id, booked in stays.items()
                        ],
                        "documents": docs
                    }

                    candidate = {
                        "proposal": proposal,
                        "base_total": total,
                        "base_per_traveler": costs,
                        "remaining_group_budget": cap - total,
                        "remaining_personal_budget": margins,
                        "noa_quiet_hotel": quiet,
                        "arrival_ready": format_time(
                            time_minutes(outbound["arrive"])
                            + info["transfer_min"]
                        ),
                        "departure_deadline": format_time(
                            time_minutes(inbound["depart"])
                            - info["transfer_min"]
                            - buffer
                        )
                    }

                    best[key] = (score, candidate)

        diagnostics[dest] = {
            "minimum_base_cost": minimum,
            "valid_configurations": feasible
        }

    candidates = [
        candidate
        for _, candidate in sorted(
            best.values(), key=lambda pair: pair[0]
        )
    ]

    for index, candidate in enumerate(candidates, 1):
        candidate["candidate_id"] = f"candidate_{index:03d}"

    return candidates, diagnostics


if __name__ == "__main__":
    import json

    datasets = load_datasets()

    for scenario_id in ["s1", "s2", "s3", "s4"]:
        scenario = load_scenario(scenario_id)

        candidates, diagnostics = enumerate_candidates(
            scenario, datasets
        )

        print(f"\nScenario: {scenario_id}")
        print(f"Shortlisted candidates: {len(candidates)}")
        print(json.dumps(diagnostics, indent=2))