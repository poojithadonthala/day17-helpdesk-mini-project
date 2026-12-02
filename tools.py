
import json
from pathlib import Path

from pydantic import BaseModel, Field
from langchain_core.tools import tool


# Persistent ticket storage
PROJECT_ROOT = Path(__file__).resolve().parent
TICKET_FILE = PROJECT_ROOT / "data" / "tickets.json"


def load_tickets():
    if TICKET_FILE.exists():
        with open(TICKET_FILE, "r", encoding="utf-8") as file:
            return json.load(file)

    return {
        "IT-1001": {
            "status": "Open",
            "priority": "High",
            "assigned_to": "IT Support"
        }
    }


def save_tickets(tickets):
    TICKET_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(TICKET_FILE, "w", encoding="utf-8") as file:
        json.dump(tickets, file, indent=4)


class TicketInput(BaseModel):
    ticket_id: str = Field(description="Ticket ID, for example IT-1001")


class ResetPasswordInput(BaseModel):
    username: str = Field(description="Username whose mock password must be reset")


class CreateTicketInput(BaseModel):
    username: str = Field(description="Username creating the ticket")
    issue: str = Field(description="Description of the IT issue")


@tool(args_schema=TicketInput)
def check_ticket(ticket_id: str) -> str:
    """Read the status of an existing IT support ticket."""

    ticket_id = ticket_id.strip().upper()
    tickets = load_tickets()
    ticket = tickets.get(ticket_id)

    if not ticket:
        return f"Ticket {ticket_id} not found."

    return (
        f"Ticket {ticket_id}: "
        f"Status {ticket['status']}. "
        f"Priority {ticket['priority']}. "
        f"Assigned to {ticket['assigned_to']}."
    )


@tool(args_schema=ResetPasswordInput)
def reset_password(username: str) -> str:
    """Write action: simulate resetting a user's password."""
    return f"SUCCESS: Mock password reset completed for {username}."


@tool(args_schema=CreateTicketInput)
def create_ticket(username: str, issue: str) -> str:
    """Write action: simulate creating an IT support ticket."""

    tickets = load_tickets()

    existing_numbers = [
        int(ticket_id.split("-")[1])
        for ticket_id in tickets
        if ticket_id.startswith("IT-") and ticket_id.split("-")[1].isdigit()
    ]

    next_number = max(existing_numbers, default=1000) + 1
    ticket_id = f"IT-{next_number}"

    tickets[ticket_id] = {
        "status": "Open",
        "priority": "High",
        "assigned_to": "IT Support",
        "username": username,
        "issue": issue
    }

    save_tickets(tickets)

    return (
        f"SUCCESS: Mock ticket {ticket_id} created for {username}. "
        f"Issue: {issue}"
    )


TOOL_PERMISSIONS = {
    "check_ticket": "read",
    "reset_password": "write",
    "create_ticket": "write",
}
