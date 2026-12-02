# Day 15 – MCP Helpdesk Agent

## Project Overview
This project converts the Day 14 Helpdesk Agent tools into an MCP (Model Context Protocol) server and connects them to an AI agent through an MCP client.

The system supports HR and IT policy search, support ticket retrieval, and ticket creation with explicit human approval.

## Architecture

- **MCP Server:** Exposes helpdesk functions as MCP tools using FastMCP.
- **MCP Client:** Connects to the MCP server using the MCP Python SDK.
- **AI Agent:** Uses Gemini and LangGraph to understand user requests and select tools.
- **Knowledge Base:** Uses the Day 13 hybrid RAG implementation with ChromaDB, BM25, and Reciprocal Rank Fusion.
- **Guardrails:** Validates inputs and requires human approval before creating tickets.
- **Conversation Compaction:** Summarizes conversation history to reduce the amount of history retained.

## MCP Tools

| Tool | Description | Permission |
|---|---|---|
| `search_kb` | Searches HR and IT policy documents | Read |
| `get_ticket` | Retrieves an existing support ticket | Read |
| `create_ticket` | Creates a mock IT support ticket | Write – approval required |

## Security and Validation

- Validates ticket IDs using the expected `IT-0000` format.
- Validates usernames, issue descriptions, and knowledge-base queries.
- Blocks ticket creation when explicit human approval is not provided.
- Uses an environment variable named `MCP_AUTH_TOKEN` and checks that it is configured when the MCP server starts.
- Keeps environment files and virtual environments out of Git.

**Security note:** The current implementation checks token configuration at server startup. It does not implement full client authentication or validate the token on every MCP request.

## Conversation Memory

The client maintains conversation history and periodically compacts it using a Gemini-generated summary. Testing confirmed that the agent could recall the previous question after compaction.

## Setup

1. Create and activate a Python virtual environment.
2. Install dependencies:

   `pip install -r requirements.txt`

3. Configure the required environment variables in the project `.env` file. Do not commit API keys or tokens.
4. Start the MCP client:

   `python client/mcp_client.py`

The client launches the MCP server through standard input/output (STDIO) and discovers the available tools.

## Testing Results

| Test | Result |
|---|---|
| MCP server connection | Passed |
| Discovery of all three MCP tools | Passed |
| Retrieval of ticket IT-1001 | Passed |
| HR casual leave policy search | Passed |
| Ticket creation rejected without approval | Passed |
| Conversation compaction | Passed |
| Recall after compaction | Passed |
| Invalid ticket IT-9999 handled | Passed |
| Ticket creation with approval | Passed |
| Generated ticket ID recalled | Passed |

### Successful Ticket Creation Evidence

- Ticket ID: **IT-2001**
- Username: Poojitha
- Issue: Laptop Wi-Fi not working
- Approval: Yes
- Result: Successfully created mock support ticket.

## Conclusion

The Day 15 implementation successfully connects an AI helpdesk agent to an MCP server. The agent discovers and executes MCP tools, retrieves policy information through hybrid RAG, checks tickets, and creates mock tickets only after human approval. Conversation compaction and input validation were also tested successfully.