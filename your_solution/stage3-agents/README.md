# Stage 3 — Specialist Agents

Four independently implemented and tested specialists
form the TripAgent AI planning team.

| Agent | Responsibility | Veto authority |
|---|---|---|
| Logistics | Destination, transportation and accommodation | No valid logistics configuration |
| Itinerary | Personalized daily activity schedules | Proposal only |
| Budget | Group and individual budget calculation | Financial violations |
| Compliance | Independent constraint validation | Hard constraint violations |

## Agent files

Each specialist directory contains:

- `agent.md` — role, instructions and guardrails.
- `test_input.json` — independent test input.
- `test_output.json` — actual execution result.

## Independent test results

- Logistics: Generated a valid logistics proposal.
- Itinerary: Generated a five-day personalized schedule.
- Budget: Correctly rejected a personal budget violation.
- Compliance: Correctly rejected an accessibility violation.

All four specialist agents are integrated into the
central LangGraph orchestration workflow.