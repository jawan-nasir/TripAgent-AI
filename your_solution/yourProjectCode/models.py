from typing import Literal
from pydantic import BaseModel, ConfigDict


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TransportBooking(Contract):
    transport_id: str
    date: str
    traveler_ids: list[str]


class RoomAssignment(Contract):
    room_type: Literal["single", "double"]
    traveler_ids: list[str]


class LodgingBooking(Contract):
    hotel_id: str
    check_in: str
    check_out: str
    rooms: list[RoomAssignment]


class DocumentAssignment(Contract):
    doc_id: str
    traveler_ids: list[str]


class ActivityBooking(Contract):
    activity_id: str
    start: str
    end: str
    traveler_ids: list[str]


class DayPlan(Contract):
    date: str
    items: list[ActivityBooking]


class Tradeoff(Contract):
    traveler_id: str | None = None
    issue: str
    decision: str
    reason: str


class LogisticsChoice(Contract):
    candidate_id: str
    reason: str


class ItineraryProposal(Contract):
    days: list[DayPlan]
    tradeoffs: list[Tradeoff]


class BudgetBreakdown(Contract):
    transport: float
    lodging: float
    activities: float
    documents: float
    local_transport: float


class Budget(Contract):
    total: float
    by_category: BudgetBreakdown


class ReviewAdvice(Contract):
    summary: str
    recommendations: list[str]