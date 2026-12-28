# TripAgent AI — Backend

A multi-agent travel planning system built using Python,
Claude, LangGraph and Pydantic.

## How to run

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r your_solution/yourProjectCode/requirements.txt
cp -n your_solution/yourProjectCode/.env.example your_solution/yourProjectCode/.env
python your_solution/yourProjectCode/main.py all
```

Before running the final command, configure
ANTHROPIC_API_KEY in the local .env file.

## Validate the outputs

```bash
python instructions_and_data/selfValidationTool/validate.py
```

## Results

| Scenario | Status | Cost |
|---|---|---:|
| s1 | Feasible | 18,590 ILS |
| s2 | Feasible | 14,545 ILS |
| s3 | Feasible | 15,505 ILS |
| s4 | Infeasible | Two validated alternatives |

All four scenarios passed the official validation tool.

## Architecture

- Travel Agent: LangGraph orchestration
- Logistics Agent: deterministic candidate enumeration
  and AI-assisted selection
- Itinerary Agent: personalized activity planning
- Budget Agent: deterministic financial calculations
- Compliance Agent: independent constraint validation

## Limitations

AI-generated explanations may contain inaccuracies.
The system relies on deterministic validation for hard
constraints and records technical failures separately
from proven infeasibility.

The travel dataset is fictional and does not represent
live travel availability.