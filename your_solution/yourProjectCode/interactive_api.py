import sys
import subprocess

from datetime import datetime, timezone
from threading import Thread, Lock
from uuid import uuid4
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from common import (
    CODE_DIR,
    SOLUTION_DIR,
    load_json,
    save_json,
    load_scenario,
    load_datasets,
)

from compliance_agent import validate_plan


router = APIRouter()

RUNTIME_DIR = CODE_DIR / "runtime"
RUNS_DIR = RUNTIME_DIR / "runs"
DECISIONS_DIR = RUNTIME_DIR / "decisions"

ScenarioId = Literal["s1", "s2", "s3", "s4"]

jobs = {}
lock = Lock()


def execute_run(run_id, scenario_id):
    folder = RUNS_DIR / run_id
    folder.mkdir(parents=True, exist_ok=True)

    # Run the original application in an isolated process.
    # Never overwrite the official submission outputs.
    script = """
import sys
from pathlib import Path
import main

main.OUTPUT_DIR = Path(sys.argv[2])
main.DIAGNOSTICS_DIR = main.OUTPUT_DIR / "diagnostics"
main.run_scenario(sys.argv[1])
"""

    try:
        with (folder / "execution.log").open(
            "w", encoding="utf-8"
        ) as log:

            process = subprocess.run(
                [
                    sys.executable,
                    "-u",
                    "-c",
                    script,
                    scenario_id,
                    str(folder),
                ],
                cwd=CODE_DIR,
                stdout=log,
                stderr=subprocess.STDOUT,
                timeout=900,
            )

        with lock:
            jobs[run_id]["status"] = (
                "completed"
                if process.returncode == 0
                else "failed"
            )

    except Exception as error:
        with lock:
            jobs[run_id]["status"] = "failed"
            jobs[run_id]["error"] = str(error)


@router.post("/api/runs/{scenario_id}", status_code=202)
def start_run(scenario_id: ScenarioId):
    with lock:
        if any(
            job["status"] == "running"
            for job in jobs.values()
        ):
            raise HTTPException(
                status_code=409,
                detail="A scenario is already running.",
            )

        run_id = uuid4().hex

        jobs[run_id] = {
            "id": run_id,
            "scenario_id": scenario_id,
            "status": "running",
        }

    Thread(
        target=execute_run,
        args=(run_id, scenario_id),
        daemon=True,
    ).start()

    return {"run_id": run_id, "status": "running"}


@router.get("/api/runs/{run_id}")
def get_run(run_id: str):
    with lock:
        if run_id not in jobs:
            raise HTTPException(404, "Run not found.")

        job = dict(jobs[run_id])

    folder = RUNS_DIR / run_id
    log_path = folder / "execution.log"

    job["log"] = (
        log_path.read_text(
            encoding="utf-8", errors="replace"
        )[-30000:]
        if log_path.exists()
        else ""
    )

    if job["status"] == "completed":
        scenario_id = job["scenario_id"]

        job["plan"] = load_json(
            folder / f"trip_plan_{scenario_id}.json"
        )

        job["trace"] = load_json(
            folder / f"trace_{scenario_id}.json"
        )

    return job


class HumanDecision(BaseModel):
    alternative_index: int | None = None
    acknowledge_conditions: bool = False


@router.post("/api/scenarios/{scenario_id}/decision")
def record_decision(
    scenario_id: ScenarioId,
    decision: HumanDecision,
):
    path = (
        SOLUTION_DIR / "outputs" /
        f"trip_plan_{scenario_id}.json"
    )

    plan = load_json(path)

    if plan["status"] != "infeasible":
        raise HTTPException(
            400,
            "This scenario does not require human approval.",
        )

    selected = None

    if decision.alternative_index is not None:
        index = decision.alternative_index

        if not 0 <= index < len(plan["alternatives"]):
            raise HTTPException(
                400,
                "Invalid alternative.",
            )

        if not decision.acknowledge_conditions:
            raise HTTPException(
                400,
                "The alternative's conditions must be acknowledged.",
            )

        selected = plan["alternatives"][index]

        validation = validate_plan(
            load_scenario(scenario_id),
            selected,
            load_datasets(),
            selected["relaxes"],
        )

        if not validation["passed"]:
            raise HTTPException(
                400,
                "This alternative failed validation.",
            )

    result = {
        "scenario_id": scenario_id,
        "status": (
            "conditionally_selected"
            if selected is not None
            else "rejected"
        ),
        "alternative_index": decision.alternative_index,
        "destination": (
            selected["destination"]
            if selected else None
        ),
        "relaxes": (
            selected["relaxes"]
            if selected else []
        ),
        "recorded_at": datetime.now(
            timezone.utc
        ).isoformat(),
    }

    save_json(
        DECISIONS_DIR / f"{scenario_id}.json",
        result,
    )

    return result


@router.get("/api/scenarios/{scenario_id}/decision")
def get_decision(scenario_id: ScenarioId):
    path = DECISIONS_DIR / f"{scenario_id}.json"

    if not path.exists():
        return {"status": "pending"}

    return load_json(path)