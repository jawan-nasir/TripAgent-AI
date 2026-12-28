# Travel Agent Workflow

```mermaid
flowchart TD
    S([Scenario input]) --> T[Travel Agent]
    T <--> L[Logistics Agent]
    T <--> I[Itinerary Agent]
    T <--> B[Budget Agent]
    T <--> C[Compliance Agent]

    T --> D{Validation result}

    D -->|All mandatory checks pass| F[Feasible plan]
    D -->|Recoverable failure| R{Rounds remaining?}

    R -->|Yes| T
    R -->|No| U[Unresolved - manual review]

    D -->|No strict logistics solution| A[Evaluate conditional alternatives]
    A --> T
    A --> V{Two alternatives validated?}

    V -->|Yes| H[Human escalation - infeasible plan]
    V -->|No| U

    F --> O[Trip plan and execution trace]
    H --> O

    classDef coordinator fill:#2563eb,color:white
    classDef specialist fill:#334155,color:white
    classDef approved fill:#15803d,color:white
    classDef escalation fill:#b45309,color:white

    class T coordinator
    class L,I,B,C specialist
    class F approved
    class H,U escalation
```

Every specialist response returns to the Travel Agent.
The orchestrator controls execution order and revision
routing.

Conditional alternatives use the same LangGraph
workflow with an explicitly identified relaxation.