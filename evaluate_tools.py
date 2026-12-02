
import csv
import json
import os
import time

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from client.mcp_client import agent

load_dotenv()

# Five evaluation test cases
TEST_CASES = [
    {
        "input": "Find the casual leave carry-forward rules in the HR policy.",
        "expected_tool": "search_kb",
        "expected_args": {"query": "casual leave carry forward"},
        "match": "contains"
    },
    {
        "input": "Search the knowledge base for IT portal access policy.",
        "expected_tool": "search_kb",
        "expected_args": {"query": "IT portal access"},
        "match": "contains"
    },
    {
        "input": "Check the status of ticket IT-1001.",
        "expected_tool": "get_ticket",
        "expected_args": {"ticket_id": "IT-1001"},
        "match": "exact"
    },
    {
        "input": "Check the status of ticket IT-9999.",
        "expected_tool": "get_ticket",
        "expected_args": {"ticket_id": "IT-9999"},
        "match": "exact"
    },
    {
        "input": "Create a support ticket for username student01. Issue: Unable to access the college portal.",
        "expected_tool": "create_ticket",
        "expected_args": {
            "username": "student01",
            "issue": "Unable to access the college portal"
        },
        "match": "exact"
    }
]


def get_tool_calls(messages):
    """Extract tool calls from agent messages."""
    calls = []

    for message in messages:
        for call in getattr(message, "tool_calls", []) or []:
            calls.append({
                "name": call["name"],
                "args": call.get("args", {})
            })

    return calls


import string

def normalize_text(value):
    return " ".join(
        str(value).strip().rstrip(string.punctuation).lower().split()
    )

def check_arguments(actual, expected, match):
    if match == "exact":
        if set(actual.keys()) != set(expected.keys()):
            return False

        for key, expected_value in expected.items():
            if normalize_text(actual.get(key, "")) != normalize_text(expected_value):
                return False

        return True

    if match == "contains":
        actual_query = normalize_text(actual.get("query", ""))
        expected_query = normalize_text(expected.get("query", ""))
        return all(word in actual_query.split() for word in expected_query.split())

    return False


def get_final_answer(messages):
    """Get the agent's final response."""

    for message in reversed(messages):
        if (
            getattr(message, "type", "") == "ai"
            and not getattr(message, "tool_calls", [])
        ):
            content = message.content

            if isinstance(content, list):
                return " ".join(
                    str(part.get("text", part))
                    if isinstance(part, dict)
                    else str(part)
                    for part in content
                )

            return str(content)

    return "No final answer found."


def get_tokens(messages):
    """Collect token usage reported by Gemini."""

    input_tokens = 0
    output_tokens = 0

    for message in messages:
        usage = getattr(message, "usage_metadata", None) or {}

        input_tokens += usage.get("input_tokens", 0)
        output_tokens += usage.get("output_tokens", 0)

    return input_tokens, output_tokens


def main():

    results = []

    print("=" * 55)
    print("DAY 16 - TOOL-CALLING AGENT EVALUATION")
    print("=" * 55)

    for number, test in enumerate(TEST_CASES, start=1):

        print("\n" + "-" * 55)
        print(f"TEST CASE {number}")
        print("Input:", test["input"])
        print("Expected tool:", test["expected_tool"])
        print("Expected arguments:", test["expected_args"])

        start_time = time.perf_counter()

        # Run the existing Helpdesk Agent
        response = agent.invoke({
            "messages": [
                HumanMessage(content=test["input"])
            ]
        })

        latency = time.perf_counter() - start_time
        messages = response["messages"]

        # Extract actual tool calls
        calls = get_tool_calls(messages)

        actual_tool = calls[0]["name"] if calls else "None"
        actual_args = calls[0]["args"] if calls else {}

        # Evaluate tool selection and arguments
        tool_correct = actual_tool == test["expected_tool"]

        args_correct = (
            check_arguments(
                actual_args,
                test["expected_args"],
                test["match"]
            )
            if calls else False
        )

        # Display final answer
        final_answer = get_final_answer(messages)

        print("\nActual tool:", actual_tool)
        print("Actual arguments:", actual_args)
        print("Final answer:", final_answer)

        # Human verification of final answer
        answer_check = input(
            "\nIs the final answer correct? (y/n): "
        ).strip().lower()

        final_correct = answer_check in ("y", "yes")

        task_success = (
            tool_correct and args_correct and final_correct
        )

        input_tokens, output_tokens = get_tokens(messages)

        results.append({
            "test_case": f"TC{number:02d}",
            "input": test["input"],
            "expected_tool": test["expected_tool"],
            "actual_tool": actual_tool,
            "tool_correct": tool_correct,
            "expected_args": json.dumps(test["expected_args"]),
            "actual_args": json.dumps(actual_args),
            "args_correct": args_correct,
            "final_answer": final_answer,
            "final_answer_correct": final_correct,
            "task_success": task_success,
            "steps": len(calls),
            "latency_seconds": round(latency, 3),
            "input_tokens": input_tokens,
            "output_tokens": output_tokens
        })

        print("\nTool selection correct:", tool_correct)
        print("Arguments correct:", args_correct)
        print("Final answer correct:", final_correct)
        print("Task successful:", task_success)
        print("Steps:", len(calls))
        print("Latency:", round(latency, 3), "seconds")

    # Calculate overall metrics
    total = len(results)

    tool_accuracy = sum(
        r["tool_correct"] for r in results
    ) / total * 100

    argument_accuracy = sum(
        r["args_correct"] for r in results
    ) / total * 100

    final_accuracy = sum(
        r["final_answer_correct"] for r in results
    ) / total * 100

    success_rate = sum(
        r["task_success"] for r in results
    ) / total * 100

    total_steps = sum(r["steps"] for r in results)
    total_input = sum(r["input_tokens"] for r in results)
    total_output = sum(r["output_tokens"] for r in results)

    average_latency = sum(
        r["latency_seconds"] for r in results
    ) / total

    # Save evaluation results
    os.makedirs("evaluation_results", exist_ok=True)

    with open(
        "evaluation_results/tool_results.csv",
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys()
        )

        writer.writeheader()
        writer.writerows(results)

    # Save summary
    summary = f"""
DAY 16 - TOOL-CALLING AGENT EVALUATION
=======================================

Total test cases: {total}

Tool selection accuracy: {tool_accuracy:.2f}%
Argument accuracy: {argument_accuracy:.2f}%
Final answer accuracy: {final_accuracy:.2f}%
Task success rate: {success_rate:.2f}%

Total tool calls: {total_steps}
Average latency: {average_latency:.3f} seconds

Input tokens: {total_input}
Output tokens: {total_output}
Total tokens: {total_input + total_output}

API cost: Not calculated (pricing not configured).

Detailed results:
evaluation_results/tool_results.csv
"""

    with open(
        "evaluation_results/summary.txt",
        "w",
        encoding="utf-8"
    ) as file:
        file.write(summary)

    print("\n" + "=" * 55)
    print(summary)
    print("Evaluation completed successfully.")


if __name__ == "__main__":
    main()
