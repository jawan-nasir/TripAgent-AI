
# TripAgent AI

An intelligent multi-agent travel planning system built with Python,
Claude, LangGraph, Pydantic, FastAPI and React.

TripAgent AI generates personalized group travel plans while considering
individual preferences, accessibility requirements, transportation,
accommodation, dietary restrictions, travel documents and budgets.

The system combines language-model reasoning with deterministic validation
to produce structured, explainable travel plans.

## Architecture

The system consists of five collaborating agents:

| Agent | Responsibility |
|---|---|
| Travel Agent | Coordinates the workflow, manages revisions and escalates unresolved conflicts. |
| Logistics Agent | Enumerates eligible transportation and accommodation configurations and selects suitable candidates. |
| Itinerary Agent | Generates personalized daily schedules based on traveler preferences and constraints. |
| Budget Agent | Calculates group and individual costs and identifies financial violations. |
| Compliance Agent | Independently validates mandatory constraints and identifies invalid proposals. |

LangGraph manages the communication and execution flow between the agents.

Specialist agents can propose, approve or veto a candidate. When a
problem is identified, the Travel Agent coordinates revisions within
a bounded number of attempts.

If the original constraints cannot be satisfied by the available
logistics configurations, the system evaluates conditional alternatives
and escalates the decision to a human.

## Technology Stack

- Python
- Claude API
- LangGraph
- Pydantic
- FastAPI
- Uvicorn
- React
- Vite
- Lucide React

## Installation

### Prerequisites

- Python
- Node.js and npm
- An Anthropic API key for live agent execution

Run the following commands from the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r your_solution/yourProjectCode/requirements.txt
```

Create the local environment file without overwriting an existing one:

```bash
cp -n your_solution/yourProjectCode/.env.example your_solution/yourProjectCode/.env
```

Configure `ANTHROPIC_API_KEY` in the local `.env` file.

The real API key must never be committed to Git.

## Interactive Web Application

TripAgent AI includes a React dashboard connected to a FastAPI backend.

The dashboard allows users to explore the saved validated results,
execute new scenarios and review human decision requests.

### Features

- View all four travel scenarios.
- Explore personalized daily itineraries.
- Inspect individual traveler assignments.
- View transportation and accommodation arrangements.
- Analyze group and personal budgets.
- Review the five-agent execution workflow.
- Inspect and filter execution traces.
- Review planning decisions and tradeoffs.
- Export trip plans and execution traces as JSON.
- Execute scenarios live.
- Conditionally select or reject alternatives requiring human approval.

### Running the Web Application

Two terminals are required.

#### Terminal 1 — Backend

From the repository root:

```bash
source .venv/bin/activate
python -m uvicorn api:app --app-dir your_solution/yourProjectCode --host 127.0.0.1 --port 8000
```

Backend API documentation:

http://127.0.0.1:8000/docs

#### Terminal 2 — Frontend

From the repository root:

```bash
cd your_solution/yourProjectCode/frontend
npm install
npm run dev
```

Open the application:

http://127.0.0.1:5173

The frontend communicates with the backend through the Vite API proxy.

## Human-in-the-Loop

When mandatory constraints cannot all be satisfied, the system returns
an infeasible result and validated conditional alternatives.

For example, scenario s4 requires an international destination,
participation of all travelers and compliance with the group budget.

The available destinations present conflicting constraints:

- Eilat does not satisfy the international destination requirement.
- Athens requires resolving Yael's passport validity restriction.
- London's minimum logistics cost exceeds the group budget.

The system therefore escalates the decision rather than silently
violating the original requirements.

The two validated conditional alternatives are:

| Alternative | Cost | Required condition |
|---|---:|---|
| Eilat | 15,345 ILS | Management approval for a domestic destination |
| Athens | 16,340 ILS | Passport renewal before travel |

The user can acknowledge the conditions and record a conditional
selection, or reject both alternatives.

Human decisions are persisted locally and restored when the application
is refreshed.

Selecting an alternative does not automatically modify the original
scenario, renew travel documents, confirm bookings or resume the
LangGraph workflow.

The original scenario remains infeasible under its original constraints.

## Live Execution

The frontend can initiate a new execution of the multi-agent workflow.

During execution, the application displays the execution log and
subsequently presents the generated trip plan and execution trace.

Live executions consume Claude API credits.

Live results are stored separately from the original submission outputs,
allowing the user to inspect newly generated results without replacing
the saved validated scenarios.

Human decisions in the dashboard apply to the saved alternatives.

## Command-Line Execution

The multi-agent system can also be executed directly from the command line.

From the repository root:

```bash
source .venv/bin/activate
python your_solution/yourProjectCode/main.py s2
```

To execute all four scenarios:

```bash
python your_solution/yourProjectCode/main.py all
```

These commands require a configured Anthropic API key and consume
API credits.

Unlike dashboard live execution, command-line execution can replace
the corresponding files in the submission outputs directory.

Because language-model responses are not fully deterministic,
new executions may produce different valid plans or require
additional revisions.

## Validation

To validate the saved submission outputs, run the official validation tool
from the repository root:

```bash
python instructions_and_data/selfValidationTool/validate.py
```

The validation process checks the generated travel plans and
execution traces against the assignment requirements.

The system also uses deterministic financial calculations and
independent compliance checks during the agent workflow.

## Results

The following results correspond to the saved submission outputs:

| Scenario | Status | Total cost |
|---|---|---:|
| s1 — Getting started | Feasible | 18,590 ILS |
| s2 — Busy weekend | Feasible | 14,545 ILS |
| s3 — The fine print | Feasible | 15,505 ILS |
| s4 — Management requirements | Infeasible | Two validated conditional alternatives |

All four scenarios passed the official validation tool.

The validator reported non-blocking warnings because the saved
execution traces for s1 and s3 did not require a veto.

Scenario s2 demonstrates recovery from a technical agent execution
failure through the revision mechanism.

Scenario s4 demonstrates infeasibility detection, conditional
alternative generation and escalation for human approval.

The official validator verifies the structure and validity of the
infeasible result's alternatives; it does not independently prove
global infeasibility.

## Testing

The following functionality was tested:

- Individual specialist agents.
- Multi-agent workflow execution.
- Deterministic group and individual budget calculations.
- Independent compliance validation.
- All four official submission scenarios.
- FastAPI and React integration.
- Scenario navigation and result visualization.
- Human alternative selection and rejection.
- Decision persistence across page refreshes.
- Live execution through the web application.
- React production build.

To verify the frontend production build:

```bash
cd your_solution/yourProjectCode/frontend
npm run build
```

## Output Files

Validated submission outputs are stored in:

```text
your_solution/outputs/
```

Each scenario has a corresponding trip plan and execution trace:

```text
trip_plan_s1.json
trip_plan_s2.json
trip_plan_s3.json
trip_plan_s4.json
trace_s1.json
trace_s2.json
trace_s3.json
trace_s4.json
```

Live execution data and human decision records are stored locally in:

```text
your_solution/yourProjectCode/runtime/
```

Temporary runtime data is not part of the official submission.

## Limitations

- The application uses the fictional dataset supplied by the assignment.
- It does not retrieve live travel prices or perform real bookings.
- Language-model explanations can contain inaccuracies.
- Deterministic validation remains authoritative for mandatory
  travel constraints and budget calculations.
- The system generates valid candidate plans but does not guarantee
  globally optimal itineraries.
- Human approval records conditional decisions rather than automatically
  resuming the workflow or resolving real-world requirements.
- Live job tracking is maintained in memory while the backend is running.

## Project Context

Developed for Place-IL Quest Academy — Quest 2.

The project demonstrates multi-agent collaboration, structured AI
outputs, deterministic validation, conflict resolution,
human-in-the-loop decision-making and full-stack integration.
