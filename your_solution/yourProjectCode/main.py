import argparse
from copy import deepcopy

from common import (
    DATA_DIR,
    SOLUTION_DIR,
    load_scenario,
    load_datasets,
    save_json,
)

from travel_graph import solve_variant, add_event
from compliance_agent import validator


OUTPUT_DIR = SOLUTION_DIR / "outputs"
DIAGNOSTICS_DIR = SOLUTION_DIR / "run_diagnostics"


RELAXATION_LABELS = {
    "abroad_only": "אישור טיול בישראל",
    "passport": "חידוש הדרכון לפני הנסיעה",
    "budget": "הגדלת התקציב",
}


def save_diagnostics(scenario_id, outcome, trace, details):
    path = DIAGNOSTICS_DIR / f"{scenario_id}.json"

    save_json(
        path,
        {
            "scenario_id": scenario_id,
            "outcome": outcome,
            "details": details,
            "trace": trace,
        },
    )

    print(f"Diagnostics saved to: {path}")


def explain_infeasibility(
    scenario,
    datasets,
    diagnostics,
):
    explanations = []

    names = {
        traveler["id"]: traveler["name"]
        for traveler in scenario["travelers"]
    }

    for destination, info in diagnostics.items():

        destination_info = (
            datasets["rules"]["destinations"][destination]
        )

        destination_name = destination_info["name"]

        if (
            scenario.get("abroad_only")
            and not destination_info["abroad"]
        ):
            explanations.append(
                f"{destination_name}: התרחיש מחייב יעד בחו״ל."
            )

        elif info.get("reason") == "Passport validity":

            travelers = ", ".join(
                names.get(person, person)
                for person in info.get("travelers", [])
            )

            required_until = info.get("required_until")

            explanations.append(
                f"{destination_name}: הדרכון של {travelers} "
                f"אינו עומד בדרישת התוקף עד {required_until}."
            )

        elif info.get("valid_configurations") == 0:

            minimum = info.get("minimum_base_cost")

            if (
                minimum is not None
                and minimum > scenario["group_budget_ils"]
            ):
                explanations.append(
                    f"{destination_name}: עלות הבסיס "
                    f"המינימלית היא {minimum:,.0f} ₪, "
                    f"מעל התקציב הקבוצתי של "
                    f"{scenario['group_budget_ils']:,} ₪."
                )

            else:
                explanations.append(
                    f"{destination_name}: לא נמצאה תצורת "
                    f"לוגיסטיקה שעומדת בכל מגבלות התקציב."
                )

        elif info.get("reason"):
            explanations.append(
                f"{destination_name}: {info['reason']}"
            )

    return explanations


def merge_trace(target, incoming):

    for event in incoming:
        target.append({
            **event,
            "step": len(target) + 1,
        })


def run_scenario(scenario_id):

    scenario = load_scenario(scenario_id)
    datasets = load_datasets()

    print(f"\nRunning scenario {scenario_id}...", flush=True)

    # Attempt a strict solution.

    strict_result = solve_variant(
        scenario,
        datasets,
    )

    trace = list(strict_result["trace"])
    outcome = strict_result["outcome"]

    if outcome == "feasible":

        plan = strict_result["plan"]

    elif outcome == "no_logistics":

        print(
            "No strict solution. Evaluating alternatives...",
            flush=True,
        )

        explanations = explain_infeasibility(
            scenario,
            datasets,
            strict_result.get("diagnostics", {}),
        )

        alternatives = []

        for relaxation in (
            "abroad_only",
            "passport",
            "budget",
        ):

            if (
                relaxation == "abroad_only"
                and not scenario.get("abroad_only")
            ):
                continue

            print(
                f"Testing alternative: {relaxation}",
                flush=True,
            )

            alternative_result = solve_variant(
                scenario,
                datasets,
                relaxes=[relaxation],
            )

            merge_trace(
                trace,
                alternative_result["trace"],
            )

            if alternative_result["outcome"] != "feasible":
                continue

            alternative = deepcopy(
                alternative_result["plan"]
            )

            alternative["relaxes"] = [relaxation]

            alternative["tradeoffs"].append({
                "issue": "דרישה שאינה מתקיימת בתוכנית המקורית",
                "decision": RELAXATION_LABELS[relaxation],
                "reason": (
                    "זוהי חלופה מותנית באישור אנושי. "
                    "האילוץ המקורי אינו משתנה ללא אישור."
                ),
            })

            alternatives.append(alternative)

            if len(alternatives) >= 2:
                break

        if len(alternatives) < 2:

            save_diagnostics(
                scenario_id,
                "insufficient_alternatives",
                trace,
                {
                    "validated_alternatives": len(alternatives),
                    "diagnostics": strict_result.get(
                        "diagnostics", {}
                    ),
                },
            )

            raise RuntimeError(
                "Could not generate two validated alternatives. "
                "Manual review required."
            )

        options = " או ".join(
            RELAXATION_LABELS[alternative["relaxes"][0]]
            for alternative in alternatives
        )

        plan = {
            "scenario_id": scenario_id,
            "status": "infeasible",
            "violated_constraints": explanations,
            "question_for_human": (
                f"נועה, איזו חלופה תרצי לאשר: {options}?"
            ),
            "alternatives": alternatives,
        }

        add_event(
            trace,
            "travel_agent",
            "escalate",
            "Strict constraints are infeasible. "
            "Two validated conditional alternatives "
            "are available for human approval.",
            max(event["round"] for event in trace),
        )

    else:

        # Preserve diagnostics instead of losing them.

        save_diagnostics(
            scenario_id,
            outcome,
            trace,
            {
                "feedback": strict_result.get("feedback"),
                "diagnostics": strict_result.get("diagnostics"),
                "round": strict_result.get("round"),
            },
        )

        print("\nLAST FEEDBACK:")
        print(strict_result.get("feedback"))

        raise RuntimeError(
            f"Scenario {scenario_id} unresolved. "
            "Inspect the saved diagnostic file."
        )

    # Final independent validation.

    world = validator.World(
        str(DATA_DIR / "data")
    )

    failures, warnings = validator.check_trip_plan(
        world,
        scenario,
        deepcopy(plan),
    )

    trace_failures, trace_warnings = validator.check_trace(
        trace,
        scenario,
        plan["status"],
    )

    failures.extend(trace_failures)
    warnings.extend(trace_warnings)

    if failures:

        save_diagnostics(
            scenario_id,
            "validation_failed",
            trace,
            {
                "failures": failures,
                "warnings": warnings,
                "plan": plan,
            },
        )

        raise RuntimeError(
            f"Final validation failed: {failures}"
        )

    save_json(
        OUTPUT_DIR / f"trip_plan_{scenario_id}.json",
        plan,
    )

    save_json(
        OUTPUT_DIR / f"trace_{scenario_id}.json",
        trace,
    )

    print("\n" + "=" * 50)
    print(f"Scenario: {scenario_id}")
    print(f"Status: {plan['status']}")
    print("Final validation: PASSED")

    if plan["status"] == "feasible":
        print(
            f"Total budget: "
            f"{plan['budget']['total']:,.0f} ILS"
        )

    else:
        print(
            f"Validated alternatives: "
            f"{len(plan['alternatives'])}"
        )

    print(f"Trace events: {len(trace)}")

    if warnings:
        print(f"Warnings: {warnings}")

    print(f"Results saved to: {OUTPUT_DIR}")
    print("=" * 50)

    return plan, trace


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="TripAgent AI - Multi-Agent Travel Planner"
    )

    parser.add_argument(
        "scenarios",
        nargs="+",
        choices=["s1", "s2", "s3", "s4", "all"],
    )

    args = parser.parse_args()

    scenarios = (
        ["s1", "s2", "s3", "s4"]
        if "all" in args.scenarios
        else args.scenarios
    )

    for scenario_id in scenarios:
        run_scenario(scenario_id)