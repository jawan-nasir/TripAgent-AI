from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from logistics_agent import run_logistics
from itinerary_agent import run_itinerary
from budget_agent import run_budget
from compliance_agent import run_compliance


MAX_ROUNDS = 3


class TravelState(TypedDict, total=False):
    scenario: dict
    datasets: dict
    relaxes: list

    round: int
    candidate: dict
    logistics_reason: str
    itinerary: dict
    plan: dict

    feedback: dict
    last_result: dict | None
    diagnostics: dict

    trace: list
    next_node: str
    outcome: str


def add_event(
    trace,
    agent,
    action,
    summary,
    round_number,
    relaxes=(),
):
    variant = (
        ", ".join(relaxes)
        if relaxes
        else "strict"
    )

    print(
        f"[{variant}] Round {round_number} | "
        f"{agent} | {action}: {summary}",
        flush=True,
    )

    trace.append({
        "step": len(trace) + 1,
        "agent": agent,
        "action": action,
        "summary": f"[{variant}] {summary}",
        "round": round_number,
    })


def safe_execute(agent_name, function):
    try:
        return {"last_result": function()}

    except Exception as error:
        return {
            "last_result": {
                "agent": agent_name,
                "action": "veto",
                "execution_error": True,
                "reason": (
                    f"Execution failed: "
                    f"{type(error).__name__}: {error}"
                ),
            }
        }


# Specialist nodes

def logistics_node(state: TravelState):
    return safe_execute(
        "logistics",
        lambda: run_logistics(
            state["scenario"],
            state["datasets"],
            relaxes=state["relaxes"],
            feedback=state.get("feedback"),
        ),
    )


def itinerary_node(state: TravelState):
    return safe_execute(
        "itinerary",
        lambda: run_itinerary(
            state["scenario"],
            state["candidate"],
            state["datasets"],
            relaxes=state["relaxes"],
            feedback=state.get("feedback"),
            previous_itinerary=state.get("itinerary"),
        ),
    )


def budget_node(state: TravelState):
    return safe_execute(
        "budget",
        lambda: run_budget(
            state["scenario"],
            state["plan"],
            state["datasets"],
            relaxes=state["relaxes"],
        ),
    )


def compliance_node(state: TravelState):
    return safe_execute(
        "compliance",
        lambda: run_compliance(
            state["scenario"],
            state["plan"],
            state["datasets"],
            relaxes=state["relaxes"],
        ),
    )


# Central orchestrator

def travel_agent(state: TravelState):
    trace = list(state.get("trace", []))
    round_number = state["round"]
    relaxes = state["relaxes"]
    result = state.get("last_result")

    def log(agent, action, summary):
        add_event(
            trace,
            agent,
            action,
            summary,
            round_number,
            relaxes,
        )

    def route(
        target,
        summary,
        action="propose",
        **updates,
    ):
        log("travel_agent", action, summary)

        return {
            **updates,
            "next_node": target,
            "last_result": None,
            "round": round_number,
            "trace": trace,
        }

    def revise(target, feedback):
        nonlocal round_number

        if round_number >= MAX_ROUNDS:
            return route(
                "end",
                "Maximum revision rounds reached.",
                action="escalate",
                outcome="unresolved",
                feedback=feedback,
            )

        round_number += 1

        return route(
            target,
            f"Requested correction from {target}.",
            action="revise",
            feedback=feedback,
        )

    # First invocation

    if result is None:
        return route(
            "logistics",
            "Received scenario. Requesting logistics proposal.",
        )

    agent = result["agent"]
    action = result["action"]

    advice = result.get("advice") or {}

    summary = (
        result.get("reason")
        or advice.get("summary")
        or f"{agent} returned {action}."
    )

    log(agent, action, summary)

    # Technical failures are not evidence of infeasibility.

    if result.get("execution_error"):
        return revise(agent, {
            "execution_error": result["reason"]
        })

    # Process Logistics Agent response.

    if agent == "logistics":

        if action == "veto":
            return route(
                "end",
                "No eligible logistics candidate found.",
                action="veto",
                outcome="no_logistics",
                diagnostics=result.get("diagnostics", {}),
            )

        return route(
            "itinerary",
            "Logistics proposal received. Requesting schedule.",
            candidate=result["candidate"],
            logistics_reason=result["reason"],
            diagnostics=result.get("diagnostics", {}),
            itinerary=None,
            feedback=None,
        )

    # Process Itinerary Agent response.

    if agent == "itinerary":
        itinerary = result["proposal"]

        plan = {
            "scenario_id": state["scenario"]["scenario_id"],
            "status": "feasible",
            **state["candidate"]["proposal"],
            **itinerary,
        }

        # Preserve the logistics decision explanation.
        plan["tradeoffs"] = [
            {
                "issue": "בחירת יעד, תחבורה ולינה",
                "decision": "נבחרה הצעת הלוגיסטיקה",
                "reason": state["logistics_reason"],
            },
            *itinerary["tradeoffs"],
        ]

        return route(
            "budget",
            "Schedule received. Requesting financial review.",
            itinerary=itinerary,
            plan=plan,
        )

    # Process Budget Agent response.

    if agent == "budget":

        if action == "veto":
            return revise("itinerary", {
                "source": "budget",
                "report": result["report"],
                "recommendations": advice.get(
                    "recommendations", []
                ),
            })

        plan = {
            **state["plan"],
            "budget": result["report"]["budget"],
        }

        return route(
            "compliance",
            "Budget approved. Requesting compliance review.",
            plan=plan,
        )

    # Process Compliance Agent response.

    if agent == "compliance":

        if action == "veto":
            return revise("itinerary", {
                "source": "compliance",
                "report": result["report"],
                "recommendations": advice.get(
                    "recommendations", []
                ),
            })

        return route(
            "end",
            "All mandatory constraints passed.",
            action="approve",
            outcome="feasible",
        )

    raise ValueError(f"Unknown agent: {agent}")


# LangGraph definition

def build_graph():
    workflow = StateGraph(TravelState)

    workflow.add_node("travel_agent", travel_agent)

    workflow.add_node("logistics", logistics_node)
    workflow.add_node("itinerary", itinerary_node)
    workflow.add_node("budget", budget_node)
    workflow.add_node("compliance", compliance_node)

    workflow.add_edge(START, "travel_agent")

    for specialist in (
        "logistics",
        "itinerary",
        "budget",
        "compliance",
    ):
        workflow.add_edge(
            specialist,
            "travel_agent",
        )

    workflow.add_conditional_edges(
        "travel_agent",
        lambda state: state["next_node"],
        {
            "logistics": "logistics",
            "itinerary": "itinerary",
            "budget": "budget",
            "compliance": "compliance",
            "end": END,
        },
    )

    return workflow.compile()


graph = build_graph()


def solve_variant(
    scenario,
    datasets,
    relaxes=(),
):
    initial_state = {
        "scenario": scenario,
        "datasets": datasets,
        "relaxes": list(relaxes),
        "round": 1,
        "trace": [],
        "last_result": None,
    }

    return graph.invoke(
        initial_state,
        config={"recursion_limit": 60},
    )