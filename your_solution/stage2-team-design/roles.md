# תכנון הצוות: תפקידים

# Stage 2: Multi-Agent Team Design

## Technology

- Claude Sonnet 5.6
- LangGraph for orchestration
- Python for deterministic calculations and validation
- Pydantic for structured data validation

## Agent responsibilities

| Agent | Responsibility | Input | Output | Tools and data | Guardrails | Veto authority | Motivation |
|---|---|---|---|---|---|---|---|
| Travel Agent | Coordinates the complete planning process | Scenario, agent responses, shared state | Final trip plan and execution trace | LangGraph, Claude, JSON schemas | Cannot override hard constraints or exceed three revision rounds | Rejects unvalidated plans | The single agent lacks independent supervision |
| Logistics Agent | Selects destinations, transport, accommodation and required documents | Scenario, feasibility information | Logistics proposal | transport.json, hotels.json, rules.json | Uses only catalog identifiers and available options | Invalid or unavailable logistics | Separates complex travel requirements from activity planning |
| Budget Agent | Computes costs and evaluates financial feasibility | Scenario and candidate plan | Budget breakdown, personal costs and approval or veto | Deterministic Python calculations and catalog prices | Never estimates prices or silently exceeds budgets | Group or personal budget violations | Stage 1 budget category inconsistency and limited budget margins |
| Itinerary Agent | Builds daily schedules and handles preferences | Scenario, logistics proposal, available budget | Daily activities and tradeoffs | activities.json, rules.json | Respects schedules, duration and traveler requirements | Invalid activity schedules | Stage 1 weak scheduling justification |
| Compliance Agent | Independently reviews constraints and factual consistency | Scenario and complete candidate plan | Validation report and approval or veto | Python validators, catalog and scenario data | Cannot silently relax requirements or approve invalid plans | Hard constraint violations and inaccurate factual claims | Stage 1 incorrect preference explanation |

## Why this team?

The team separates planning, financial calculation,
and independent verification.

Logistics and itinerary agents specialize in different
planning decisions. Budget and compliance agents review
the resulting proposals independently.

These responsibilities are deliberately separated so
the agents cannot simply approve their own decisions.

All agent communication passes through the Travel Agent.

The architecture is limited to five agents to avoid
unnecessary complexity, API costs and communication.

## Decision-making principle

Claude proposes and explains decisions.

Python calculates exact costs and verifies objective
constraints.

LangGraph controls execution order, shared state,
revision limits and human escalation.

No language model can override a deterministic
hard constraint violation.