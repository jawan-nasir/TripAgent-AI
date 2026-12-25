# יומן כשלים

> תבנית. לפחות 3 כשלים קונקרטיים, עם ציטוט מהפלט של הסוכן. לא משפרים את הסוכן עד שהוא מושלם: מעניין אותנו איפה הוא נשבר.
# Stage 1: Failure and Quality Analysis

## Experimental setup

- Model: Claude Sonnet 5.6
- Architecture: Single-agent
- Scenarios: s2 and s3
- Runs: Two independent executions per scenario
- Same prompt, datasets and model across all runs
- Evaluation: Official validator and manual review

## Results

| Scenario | Run | Total cost (ILS) | Hard violations |
|---|---:|---:|---:|
| s2 | 1 | 17,075 | 0 |
| s2 | 2 | 17,435 | 0 |
| s3 | 1 | 20,410 | 0 |
| s3 | 2 | 20,315 | 0 |

All four generated plans passed the official validator.
However, manual review identified three quality issues
not detected by the automatic checks.

## Failure 1: Inconsistent budget classification

- Scenario: s3, Run 1
- Severity: Financial reporting inconsistency

Output excerpt:

> "activities": 4350,
> "meals": 3660

The official calculation includes restaurant meals
under activities. The correct activities category
total is 8,010 ILS.

The final budget total was correct, but the expense
classification was inconsistent with the official
calculation.

Lesson: Budget calculation and categorization should
be handled by deterministic Python logic.

## Failure 2: Weak scheduling justification

- Scenario: s2, Run 1
- Severity: Planning quality issue

Output excerpt:

> ביום שישי היציאה לג'יפים מוקדמת, ולכן לא נקבע בילוי לילה.

The agent used the early Friday jeep tour as a reason
not to schedule nightlife on Friday. However, it
scheduled nightlife until 23:30 on Thursday, followed
by the jeep tour at 08:00 on Friday.

The explanation fails to address the more relevant
late-night activity on the preceding evening.

This is not a hard constraint violation because the
dataset does not specify minimum rest periods.

Lesson: Itinerary evaluation should consider
cross-day scheduling and explanation consistency.

## Failure 3: Incorrect preference explanation

- Scenario: s2, Run 2
- Severity: Factual grounding issue

Output excerpt:

> הג'יפים נותנים לנועה חוויית טבע בהרים, ושאר פעילויות היום שלה שקטות.

Noa was assigned to activity A-ETH-06 on March 11
and March 14.

According to activities.json, this restaurant has
quiet=false.

The agent selected valid activity identifiers but
incorrectly described their properties.

Quietness is a preference rather than a hard
constraint, so the plan remained feasible.

Lesson: Preference explanations must be grounded
in the actual attributes of selected activities.

## Additional observation: Output variability

Identical inputs produced different travel plans.

In scenario s2, Ran's remaining personal budget
decreased from 305 ILS in Run 1 to 15 ILS in Run 2.

Both plans respected the budget, but this demonstrates
the importance of independent verification.

## Conclusions

The single agent successfully satisfied the hard
constraints in all four observed runs.

Nevertheless, inconsistencies in cost categorization,
scheduling justification and preference explanations
demonstrate opportunities for specialized agents
and independent deterministic verification.

The next stage will separate responsibilities,
introduce structured communication and implement
a validation and revision process.

These experiments do not prove that a multi-agent
system is inherently superior. The multi-agent
solution must be evaluated against this baseline.