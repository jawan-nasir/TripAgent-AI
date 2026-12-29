
# TripAgent AI

Developed by Jawan Nasir for Place-IL Quest Academy — Quest 2.

TripAgent AI is a multi-agent travel planning system that generates
personalized, constraint-aware travel plans using five collaborating agents.

## Technologies

Python, Claude, LangGraph, Pydantic, FastAPI, React and Vite.

## Demo Video

[▶ Watch the TripAgent AI Demo](https://github.com/jawan-nasir/TripAgent-AI/releases)

An 81-second demonstration showcasing multi-agent collaboration, deterministic validation, conflict resolution, and human-in-the-loop decision-making.

## Features

- Multi-agent collaboration and conflict resolution
- Personalized travel itineraries
- Deterministic budget and compliance validation
- Explainable planning decisions and execution traces
- Human-in-the-loop escalation and conditional decisions
- Interactive dashboard with live agent execution

## Architecture

```mermaid
flowchart TD
    U[User / Scenario] --> T[Travel Agent]
    T <--> L[Logistics Agent]
    T <--> I[Itinerary Agent]
    T <--> B[Budget Agent]
    T <--> C[Compliance Agent]
    T --> D{Constraints satisfied?}
    D -->|Yes| P[Validated Trip Plan]
    D -->|No feasible logistics| H[Human Decision]
    H --> A[Conditional Alternatives]
    D -->|Revision needed| T
```

## How to Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r your_solution/yourProjectCode/requirements.txt
cp -n your_solution/yourProjectCode/.env.example your_solution/yourProjectCode/.env
```

Configure `ANTHROPIC_API_KEY` in the local `.env` file.

Run the multi-agent system:

```bash
python your_solution/yourProjectCode/main.py all
```

Live agent execution consumes API credits and may generate different
plans from the saved submission results.

For the interactive web application, see the
[complete setup instructions](your_solution/yourProjectCode/README.md).

## Validation Results

| Scenario | Status | Cost |
|---|---|---:|
| s1 | Feasible | 18,590 ILS |
| s2 | Feasible | 14,545 ILS |
| s3 | Feasible | 15,505 ILS |
| s4 | Infeasible | Two validated conditional alternatives |

All four scenarios passed the official validation tool.

```bash
python instructions_and_data/selfValidationTool/validate.py
```

## Project Structure

- [Stage 1 — Single Agent](your_solution/stage1-single-agent/)
- [Stage 2 — Team Design](your_solution/stage2-team-design/)
- [Stage 3 — Specialist Agents](your_solution/stage3-agents/)
- [Stage 4 — Travel Agent](your_solution/stage4-travel-agent/)
- [Validated Outputs](your_solution/outputs/)
- [Project Implementation](your_solution/yourProjectCode/)

## Acknowledgments

The original assignment instructions and fictional travel dataset
were provided by Place-IL.

© Place IL — Original assignment materials.
