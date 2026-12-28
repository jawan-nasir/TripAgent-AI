# Stage 1 — Single-Agent Baseline

A single Claude Sonnet 5.6 agent was given responsibility
for the entire travel planning process.

## Experimental setup

- Model: Claude Sonnet 5.6
- Language: Python
- Scenarios: s2 and s3
- Two independent runs per scenario
- Four total experimental runs

## Results

All four baseline plans passed the official validator.
However, qualitative review identified inconsistencies
in budget categorization, preference explanations
and schedule-related reasoning.

These findings motivated the separation of planning,
financial calculation and independent validation into
specialized agents.

## Files

- `prompt.md` — full single-agent prompt.
- `failure-log.md` — observed weaknesses and lessons.
- `runs/` — actual outputs, execution metadata
  and validation results.