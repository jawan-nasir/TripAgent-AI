import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from anthropic import Anthropic, APIError
from dotenv import load_dotenv


# Project paths
CODE_DIR = Path(__file__).resolve().parent
ROOT_DIR = CODE_DIR.parents[1]
DATA_DIR = ROOT_DIR / "instructions_and_data"
STAGE1_DIR = ROOT_DIR / "your_solution" / "stage1-single-agent"

load_dotenv(CODE_DIR / ".env")


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_prompt():
    content = (STAGE1_DIR / "prompt.md").read_text(
        encoding="utf-8"
    )

    return content.split("<!-- BEGIN_PROMPT -->")[1].split(
        "<!-- END_PROMPT -->"
    )[0].strip()


def load_scenario(scenario_id):
    return load_json(
        DATA_DIR / "scenarios" / f"{scenario_id}.json"
    )


def load_datasets():
    return {
        path.stem: load_json(path)
        for path in sorted((DATA_DIR / "data").glob("*.json"))
    }


def run_agent(scenario_id):
    prompt = load_prompt()

    agent_input = {
        "scenario": load_scenario(scenario_id),
        "datasets": load_datasets(),
        "output_schema": load_json(
            DATA_DIR / "output-format" / "trip_plan.schema.json"
        ),
        "output_guide": (
            DATA_DIR / "output-format" / "README.md"
        ).read_text(encoding="utf-8")
    }

    if not os.getenv("ANTHROPIC_API_KEY"):
        raise RuntimeError("ANTHROPIC_API_KEY is missing.")

    model = os.environ["CLAUDE_MODEL"]
    client = Anthropic()

    print(f"Running scenario {scenario_id} using {model}...")

    try:
        response = client.messages.create(
            model=model,
            max_tokens=12000,
            system=prompt,
            messages=[
                {
                    "role": "user",
                    "content": json.dumps(
                        agent_input, ensure_ascii=False
                    )
                }
            ]
        )
    except APIError as error:
        print(f"API request failed: {type(error).__name__}")
        raise SystemExit(1) from None

    raw_output = "\n".join(
        block.text
        for block in response.content
        if block.type == "text"
    )

    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    run_dir = STAGE1_DIR / "runs" / f"{scenario_id}_{timestamp}"
    run_dir.mkdir(parents=True, exist_ok=False)

    # Preserve the original model response
    (run_dir / "raw_output.txt").write_text(
        raw_output, encoding="utf-8"
    )

    # Record execution information
    metadata = {
        "scenario_id": scenario_id,
        "model": response.model,
        "stop_reason": response.stop_reason,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens
    }

    (run_dir / "metadata.json").write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8"
    )

    try:
        plan = json.loads(raw_output)

        (run_dir / "trip_plan.json").write_text(
            json.dumps(plan, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )

        print("JSON parsing successful.")

    except json.JSONDecodeError as error:
        print(f"Invalid JSON: {error}")
        print("Original response saved for failure analysis.")

    print(f"Stop reason: {response.stop_reason}")
    print(f"Input tokens: {response.usage.input_tokens}")
    print(f"Output tokens: {response.usage.output_tokens}")
    print(f"Results saved to: {run_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario", choices=["s2", "s3"])
    args = parser.parse_args()

    run_agent(args.scenario)