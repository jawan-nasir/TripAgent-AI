# Stage 2 — Multi-Agent Team Design

The system separates travel planning into five agents
with clearly defined responsibilities.

## Architecture

| Agent | Responsibility |
|---|---|
| Travel Agent | Central LangGraph orchestration |
| Logistics Agent | Destination, transportation and accommodation |
| Itinerary Agent | Daily activities and traveler preferences |
| Budget Agent | Deterministic financial validation |
| Compliance Agent | Independent constraint validation |

## Design principles

- Separation of responsibilities.
- Centralized agent communication.
- Grounding in the official datasets.
- Deterministic validation of hard constraints.
- Structured AI outputs.
- Explicit veto authority and bounded revision loops.

## Files

- `roles.md` — roles, responsibilities and guardrails.
- `team-diagram.md` — multi-agent architecture diagram.