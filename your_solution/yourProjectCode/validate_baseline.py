import json
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "instructions_and_data"
RUNS_DIR = ROOT_DIR / "your_solution" / "stage1-single-agent" / "runs"

# Import the challenge's official validator
sys.path.insert(
    0, str(DATA_DIR / "selfValidationTool")
)

from validate import World, check_trip_plan


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def validate_runs():
    world = World(str(DATA_DIR / "data"))

    for run_dir in sorted(RUNS_DIR.iterdir()):
        if not run_dir.is_dir():
            continue

        metadata = load_json(run_dir / "metadata.json")
        scenario_id = metadata["scenario_id"]

        scenario = load_json(
            DATA_DIR / "scenarios" / f"{scenario_id}.json"
        )

        plan = load_json(run_dir / "trip_plan.json")

        failures, warnings = check_trip_plan(
            world, scenario, plan
        )

        report = {
            "scenario_id": scenario_id,
            "status": plan.get("status"),
            "passed": not failures,
            "failures": failures,
            "warnings": warnings,
            "computed_budget": plan.get("_computed")
        }

        print(f"\n--- Scenario {scenario_id} ---")
        print(json.dumps(report, indent=2, ensure_ascii=False))

        (run_dir / "validation_report.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )


if __name__ == "__main__":
    validate_runs()