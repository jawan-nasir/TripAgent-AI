from copy import deepcopy
from typing import Literal

from fastapi import FastAPI, HTTPException

from common import (
    DATA_DIR,
    SOLUTION_DIR,
    load_json,
    load_scenario,
    load_datasets,
)

from budget_agent import calculate_budget
from compliance_agent import validate_plan, validator


app = FastAPI(
    title="TripAgent AI",
    description="Multi-agent travel planning system",
    version="1.0.0",
)

OUTPUT_DIR = SOLUTION_DIR / "outputs"

ScenarioId = Literal["s1", "s2", "s3", "s4"]


@app.get("/api/health")
def health():
    return {
        "status": "online",
        "service": "TripAgent AI",
        "framework": "LangGraph",
        "agents": 5,
    }


@app.get("/api/scenarios")
def get_scenarios():
    scenarios = []

    for scenario_id in ("s1", "s2", "s3", "s4"):
        scenario = load_scenario(scenario_id)

        plan_path = (
            OUTPUT_DIR / f"trip_plan_{scenario_id}.json"
        )

        status = "not_run"

        if plan_path.exists():
            status = load_json(plan_path)["status"]

        scenarios.append({
            "id": scenario_id,
            "title": scenario["title"],
            "story": scenario["story"],
            "budget": scenario["group_budget_ils"],
            "trip": scenario["trip"],
            "status": status,
        })

    return {"scenarios": scenarios}


@app.get("/api/scenarios/{scenario_id}")
def get_scenario(scenario_id: ScenarioId):
    scenario = load_scenario(scenario_id)
    datasets = load_datasets()

    plan_path = (
        OUTPUT_DIR / f"trip_plan_{scenario_id}.json"
    )

    trace_path = (
        OUTPUT_DIR / f"trace_{scenario_id}.json"
    )

    if not plan_path.exists() or not trace_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Scenario results not found.",
        )

    plan = load_json(plan_path)
    trace = load_json(trace_path)

    candidates = (
        [plan]
        if plan["status"] == "feasible"
        else plan["alternatives"]
    )

    reports = []

    for candidate in candidates:
        relaxes = candidate.get("relaxes", [])

        reports.append({
            "destination": candidate["destination"],
            "relaxes": relaxes,
            "financial_report": calculate_budget(
                scenario,
                candidate,
                datasets,
                relaxes,
            ),
            "validation": validate_plan(
                scenario,
                candidate,
                datasets,
                relaxes,
            ),
        })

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

    return {
        "scenario": scenario,
        "plan": plan,
        "trace": trace,
        "reports": reports,
        "catalog": datasets,
        "validation": {
            "passed": not (failures + trace_failures),
            "failures": failures + trace_failures,
            "warnings": warnings + trace_warnings,
        },
    }

from interactive_api import router

app.include_router(router)