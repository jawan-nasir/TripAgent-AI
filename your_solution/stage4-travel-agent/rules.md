# Stopping, Veto and Escalation Rules

## Maximum rounds

Each constraint configuration receives at most three
rounds: one initial attempt and up to two revisions.

An API error consumes a revision attempt but does not
prove mathematical infeasibility.

## Feasible

A plan is feasible when:

- All mandatory scenario constraints are satisfied.
- All IDs are grounded in the supplied datasets.
- Group and individual budgets pass.
- Accessibility and dietary limitations pass.
- Transportation, lodging and activity timing pass.
- Independent final validation succeeds.

## Infeasible

The strict version of a scenario is infeasible when
the deterministic logistics search establishes that
no eligible configuration is available.

Return:

- violated_constraints
- question_for_human
- At least two complete validated alternatives
- Explicit relaxes values for each alternative
- An escalation event in the trace

## Human approval

Conditional alternatives are proposals only.
They do not silently change the original constraints.

For example, the Athens alternative in s4 requires
Yael's passport validity issue to be resolved.

## Unresolved executions

If execution errors persist or the revision limit is
reached, preserve diagnostic information and stop.

Do not publish an unvalidated trip plan.

## Prohibited behavior

- Inventing catalog items or prices.
- Silently relaxing hard constraints.
- Manufacturing veto events.
- Treating an API failure as proof of impossibility.
- Overriding deterministic validation with AI advice.

## Observed limitations

The official validator verifies plan constraints,
output structure and conditional alternatives, but
does not independently prove infeasibility.

Generated tradeoff explanations may still contain
inaccuracies even when deterministic calculations pass.
AI quality reviews are advisory and should be inspected.