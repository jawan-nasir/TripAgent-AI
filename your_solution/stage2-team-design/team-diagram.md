# דיאגרמת הצוות
# Team Architecture

```mermaid
flowchart TD
    S[Travel Scenario] --> TA[Travel Agent - LangGraph]

    TA <-->|Logistics proposal| L[Logistics Agent]
    TA <-->|Cost calculation and veto| B[Budget Agent]
    TA <-->|Schedule and preferences| I[Itinerary Agent]
    TA <-->|Validation and veto| C[Compliance Agent]

    TA --> P[Validated Trip Plan]
    TA --> T[Execution Trace]
    TA --> H[Human Escalation]
```

All specialist communication is mediated by the
Travel Agent. Specialists do not exchange messages
directly.

The Travel Agent manages shared state, collects
proposals, handles vetoes, requests revisions and
escalates unresolved conflicts to a human.
