import pytest
import guardrails
from guardrails import approve_action, check_step_limit
from tools import TicketInput, ResetPasswordInput, CreateTicketInput


def test_read_tool_allowed(tmp_path, monkeypatch):
    monkeypatch.setattr(guardrails, "LOG_FILE", tmp_path / "test.jsonl")
    assert approve_action("check_ticket", {}) is True


def test_write_tool_blocked_without_approval(tmp_path, monkeypatch):
    monkeypatch.setattr(guardrails, "LOG_FILE", tmp_path / "test.jsonl")
    assert approve_action("create_ticket", {}) is False


def test_write_tool_allowed_with_approval(tmp_path, monkeypatch):
    monkeypatch.setattr(guardrails, "LOG_FILE", tmp_path / "test.jsonl")
    assert approve_action("create_ticket", {}, approval=True) is True


def test_unknown_tool_blocked(tmp_path, monkeypatch):
    monkeypatch.setattr(guardrails, "LOG_FILE", tmp_path / "test.jsonl")
    assert approve_action("unknown_tool", {}) is False


def test_step_limit_blocks_excess_steps(tmp_path, monkeypatch):
    monkeypatch.setattr(guardrails, "LOG_FILE", tmp_path / "test.jsonl")
    with pytest.raises(RuntimeError):
        check_step_limit(6)


def test_ticket_input_validation():
    assert TicketInput(ticket_id="IT-1001").ticket_id == "IT-1001"


def test_create_ticket_requires_username_and_issue():
    with pytest.raises(Exception):
        CreateTicketInput(username="student01")


def test_reset_password_requires_username():
    with pytest.raises(Exception):
        ResetPasswordInput()
