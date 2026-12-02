import json
from datetime import datetime, timezone
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, TimeoutError

from tools import TOOL_PERMISSIONS

MAX_STEPS = 5
TOOL_TIMEOUT = 10

LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / "trajectory.jsonl"


def log_event(event, details):
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event,
        "details": details
    }

    with LOG_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record) + "\n")


def check_step_limit(step):
    if step > MAX_STEPS:
        log_event("STEP_LIMIT_BLOCKED", {"step": step})
        raise RuntimeError("Maximum agent step limit exceeded.")


def approve_action(tool_name, arguments, approval=None):
    permission = TOOL_PERMISSIONS.get(tool_name)

    if permission is None:
        log_event("UNKNOWN_TOOL_BLOCKED", {"tool": tool_name})
        return False

    if permission == "read":
        log_event("READ_ALLOWED", {"tool": tool_name})
        return True

    if permission == "write":
        log_event("APPROVAL_REQUESTED", {
            "tool": tool_name,
            "arguments": arguments
        })

        if approval is True:
            log_event("WRITE_APPROVED", {"tool": tool_name})
            return True

        log_event("WRITE_BLOCKED", {
            "tool": tool_name,
            "reason": "Explicit approval not provided"
        })
        return False

    return False


def execute_with_timeout(function, arguments):
    executor = ThreadPoolExecutor(max_workers=1)
    future = executor.submit(function.invoke, arguments)

    try:
        result = future.result(timeout=TOOL_TIMEOUT)
        log_event("TOOL_SUCCESS", {"result": str(result)})
        return result

    except TimeoutError:
        future.cancel()
        log_event("TOOL_TIMEOUT", {
            "timeout_seconds": TOOL_TIMEOUT
        })
        raise TimeoutError("Tool execution exceeded 10 seconds.")

    except Exception as error:
        log_event("TOOL_ERROR", {"error": str(error)})
        raise

    finally:
        executor.shutdown(wait=False, cancel_futures=True)


def safe_execute(tool, arguments, step, approval=None):
    check_step_limit(step)

    if tool.name not in TOOL_PERMISSIONS:
        log_event("UNKNOWN_TOOL_BLOCKED", {"tool": tool.name})
        return "BLOCKED: Unknown tool."

    if not approve_action(tool.name, arguments, approval):
        return "BLOCKED: Human approval required or action not authorized."

    return execute_with_timeout(tool, arguments)
