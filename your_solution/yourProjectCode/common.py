import json
import os
from pathlib import Path

from anthropic import Anthropic, APIError
from dotenv import load_dotenv
from pydantic import ValidationError


CODE_DIR = Path(__file__).resolve().parent
ROOT_DIR = CODE_DIR.parents[1]
DATA_DIR = ROOT_DIR / "instructions_and_data"
SOLUTION_DIR = ROOT_DIR / "your_solution"
AGENTS_DIR = SOLUTION_DIR / "stage3-agents"

load_dotenv(CODE_DIR / ".env")


class AgentExecutionError(Exception):
    pass


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)

    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )


def load_scenario(scenario_id):
    return load_json(
        DATA_DIR / "scenarios" / f"{scenario_id}.json"
    )


def load_datasets():
    return {
        path.stem: load_json(path)
        for path in sorted((DATA_DIR / "data").glob("*.json"))
    }


def load_agent_prompt(agent_name):
    path = AGENTS_DIR / agent_name / "agent.md"
    content = path.read_text(encoding="utf-8")

    return content.split("<!-- BEGIN_PROMPT -->")[1].split(
        "<!-- END_PROMPT -->"
    )[0].strip()


def ask_agent(agent_name, payload, output_model, max_tokens=8000):
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise AgentExecutionError("Missing API key.")

    model = os.environ["CLAUDE_MODEL"]

    client = Anthropic(
        max_retries=2,
        timeout=180.0
    )

    try:
        response = client.messages.parse(
            model=model,
            max_tokens=max_tokens,
            system=load_agent_prompt(agent_name),
            messages=[
                {
                    "role": "user",
                    "content": json.dumps(
                        payload, ensure_ascii=False
                    )
                }
            ],
            output_format=output_model
        )
    except ValidationError as error:
        details = [
            {
                "field": item["loc"],
                "type": item["type"],
                "message": item["msg"],
            }
            for item in error.errors()
        ]

        raise AgentExecutionError(
            f"{agent_name} validation failed:\n"
            f"{json.dumps(details, indent=2, ensure_ascii=False)}"
        ) from None

    except APIError as error:
        raise AgentExecutionError(
            f"{agent_name} API failed: {type(error).__name__}"
        ) from None
    if response.stop_reason != "end_turn":
        raise AgentExecutionError(
            f"{agent_name} stopped: {response.stop_reason}"
        )

    if response.parsed_output is None:
        raise AgentExecutionError(
            f"{agent_name} returned no valid output."
        )

    usage = {
        "model": response.model,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens
    }

    return response.parsed_output.model_dump(mode="json"), usage