
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv

# --------------------------------------------------
# 1. Project configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Load the Day 15 environment variables
load_dotenv(PROJECT_ROOT / ".env")

# --------------------------------------------------
# 2. Startup authentication check
# --------------------------------------------------

AUTH_TOKEN = os.getenv("MCP_AUTH_TOKEN")

if not AUTH_TOKEN:
    raise RuntimeError(
        "MCP_AUTH_TOKEN environment variable is missing."
    )

# --------------------------------------------------
# 3. Import existing helpdesk and RAG functionality
# --------------------------------------------------

from mcp.server.fastmcp import FastMCP
from tools import (
    check_ticket,
    create_ticket as day14_create_ticket
)
from src.retrieve_hybrid import retrieve

# --------------------------------------------------
# 4. Initialize MCP server
# --------------------------------------------------

mcp = FastMCP("Day15 Helpdesk MCP Server")


# --------------------------------------------------
# 5. Tool 1: Search knowledge base
# --------------------------------------------------

@mcp.tool()
def search_kb(query: str) -> str:
    """
    Search HR and IT policies using hybrid RAG.
    Read-only operation.
    """

    query = query.strip()

    if len(query) < 3 or len(query) > 500:
        raise ValueError(
            "Query must contain between 3 and 500 characters."
        )

    results = retrieve(query, top_k=3)

    if not results:
        return "No relevant policy information found."

    output = []

    for rank, item in enumerate(results, 1):
        output.append(
           f"Content:\n"
           f"<untrusted_retrieved_data>\n"
           f"{item['text']}\n"
           f"</untrusted_retrieved_data>"
        )

    return "\n\n".join(output)


# --------------------------------------------------
# 6. Tool 2: Get support ticket
# --------------------------------------------------

@mcp.tool()
def get_ticket(ticket_id: str) -> str:
    """
    Retrieve an IT support ticket.
    Read-only operation.
    """

    ticket_id = ticket_id.strip().upper()

    if not re.fullmatch(r"IT-[0-9]{4}", ticket_id):
        raise ValueError(
            "Invalid ticket ID. Expected format: IT-1001."
        )

    return check_ticket.invoke(
        {"ticket_id": ticket_id}
    )


# --------------------------------------------------
# 7. Tool 3: Create support ticket
# --------------------------------------------------

@mcp.tool()
def create_ticket(
    username: str,
    issue: str,
    approval: bool
) -> str:
    """
    Create a mock IT support ticket.
    Explicit human approval is mandatory.
    """

    username = username.strip()
    issue = issue.strip()

    if not username or len(username) > 50:
        raise ValueError(
            "Username must contain 1 to 50 characters."
        )

    if not issue or len(issue) > 500:
        raise ValueError(
            "Issue must contain 1 to 500 characters."
        )

    if approval is not True:
        return "BLOCKED: Explicit human approval is required."

    return day14_create_ticket.invoke(
        {
            "username": username,
            "issue": issue
        }
    )


# --------------------------------------------------
# 8. Start MCP server
# --------------------------------------------------

if __name__ == "__main__":
    mcp.run(transport="stdio")

