# Travel Agent — Central Orchestrator

## Role

Coordinates four specialized agents and produces a
validated travel plan or conditional alternatives
requiring human approval.

## Implementation

The Travel Agent is implemented as a deterministic
LangGraph orchestrator using StateGraph, shared state,
conditional routing and bounded revision loops.

The specialists use Claude Sonnet 5.6 with Pydantic
structured outputs and deterministic Python tools.

## Full operational instructions

1. Load the scenario and official travel datasets.
2. Request a logistics proposal containing the
   destination, transportation, accommodation
   and required documents.
3. Request an itinerary based on the selected
   logistics candidate.
4. Send the assembled plan to the Budget Agent.
5. If the budget is approved, send the plan to
   the Compliance Agent.
6. If a hard constraint is violated, return the
   relevant feedback for revision.
7. Retry technical execution failures without
   treating them as evidence of infeasibility.
8. Limit each constraint configuration to three
   rounds, including the initial attempt.
9. Approve only after financial and compliance
   checks pass.
10. If no eligible strict logistics configuration
    exists, evaluate explicitly relaxed alternatives.
11. Independently validate at least two alternatives
    before escalating the decision to the user.
12. Record all agent decisions and routing events
    in the execution trace.

## Execution order

Logistics → Itinerary → Budget → Compliance.

Each specialist returns its response to the
Travel Agent before another specialist is invoked.

## Veto management

The Budget Agent and Compliance Agent have deterministic
veto authority. Their explanations cannot override Python
validation.

The Travel Agent routes feedback to the Itinerary Agent
for correction, or retries the affected specialist when
a technical execution error occurs.

## Communication

Specialists do not invoke one another.

All coordination is handled through the central
LangGraph Travel Agent and its shared state.

Every proposal, veto, revision, approval and escalation
is recorded in the execution trace.

## Infeasibility

An exhausted revision loop or API failure does not
prove that the scenario is infeasible.

Infeasibility is established through the deterministic
logistics search. Conditional alternatives are evaluated
independently, using only explicit authorized relaxations.