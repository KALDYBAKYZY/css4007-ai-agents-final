import json
import os
from types import SimpleNamespace

import httpx2
from openai import APIConnectionError, AuthenticationError

os.environ.setdefault("LLM_API_KEY", "test-key")

import agent
import logger


def make_response(content=None, tool_calls=None):
    message = SimpleNamespace(content=content, tool_calls=tool_calls)
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def make_tool_call(name, args):
    function = SimpleNamespace(name=name, arguments=json.dumps(args))
    return SimpleNamespace(id="call_1", type="function", function=function)


def make_connection_error():
    return APIConnectionError(request=httpx2.Request("POST", "https://api.openai.com"))


def make_auth_error():
    request = httpx2.Request("POST", "https://api.openai.com")
    response = httpx2.Response(401, request=request)
    return AuthenticationError("wrong key", response=response, body=None)


class FakeClient:
    def __init__(self, responses):
        self.responses = responses
        self.requests = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **kwargs):
        self.requests.append(kwargs)
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def test_agent_runs_selected_tool(monkeypatch):
    tool_call = make_tool_call("calculate_total", {"category": "food", "month": "2026-10"})
    fake = FakeClient([
        make_response(tool_calls=[tool_call]),
        make_response(content="You spent 51100 KZT on food in October 2026."),
    ])
    monkeypatch.setattr(agent, "client", fake)

    answer = agent.run_agent("How much did I spend on food in October?")

    assert answer == "You spent 51100 KZT on food in October 2026."
    assert len(fake.requests) == 2
    tool_message = fake.requests[1]["messages"][-1]
    assert tool_message["role"] == "tool"
    assert json.loads(tool_message["content"])["total"] == 51100


def test_agent_answers_without_tool(monkeypatch):
    fake = FakeClient([make_response(content="I can help you track your spending.")])
    monkeypatch.setattr(agent, "client", fake)

    answer = agent.run_agent("What can you do?")

    assert answer == "I can help you track your spending."
    assert len(fake.requests) == 1


def test_invalid_json_arguments_go_back_to_model(monkeypatch, tmp_path):
    monkeypatch.setattr(logger, "LOG_FILE", tmp_path / "tool_calls.log")
    function = SimpleNamespace(name="calculate_total", arguments="{bad json")
    tool_call = SimpleNamespace(id="call_1", type="function", function=function)
    fake = FakeClient([
        make_response(tool_calls=[tool_call]),
        make_response(content="Sorry, I could not read the request."),
    ])
    monkeypatch.setattr(agent, "client", fake)

    answer = agent.run_agent("How much did I spend on food in October?")

    assert answer == "Sorry, I could not read the request."
    tool_message = fake.requests[1]["messages"][-1]
    assert json.loads(tool_message["content"]) == {"error": "The tool arguments are not valid JSON."}


def test_agent_stops_after_max_steps(monkeypatch, tmp_path):
    monkeypatch.setattr(logger, "LOG_FILE", tmp_path / "tool_calls.log")
    tool_call = make_tool_call("get_budget", {"category": "food"})
    fake = FakeClient([make_response(tool_calls=[tool_call]) for _ in range(agent.MAX_STEPS)])
    monkeypatch.setattr(agent, "client", fake)

    answer = agent.run_agent("Check my food budget forever.")

    assert answer == agent.STEP_LIMIT_MESSAGE
    assert len(fake.requests) == agent.MAX_STEPS


def test_agent_retries_temporary_api_error(monkeypatch):
    monkeypatch.setattr(agent, "RETRY_DELAY", 0)
    fake = FakeClient([
        make_connection_error(),
        make_response(content="I can help you track your spending."),
    ])
    monkeypatch.setattr(agent, "client", fake)

    answer = agent.run_agent("What can you do?")

    assert answer == "I can help you track your spending."
    assert len(fake.requests) == 2


def test_agent_gives_safe_message_when_api_keeps_failing(monkeypatch):
    monkeypatch.setattr(agent, "RETRY_DELAY", 0)
    fake = FakeClient([make_connection_error() for _ in range(agent.MAX_ATTEMPTS)])
    monkeypatch.setattr(agent, "client", fake)

    answer = agent.run_agent("What can you do?")

    assert answer == agent.API_ERROR_MESSAGE
    assert len(fake.requests) == agent.MAX_ATTEMPTS


def test_agent_does_not_retry_wrong_api_key(monkeypatch):
    fake = FakeClient([make_auth_error()])
    monkeypatch.setattr(agent, "client", fake)

    answer = agent.run_agent("What can you do?")

    assert answer == agent.AUTH_ERROR_MESSAGE
    assert len(fake.requests) == 1


def test_agent_handles_empty_model_reply(monkeypatch):
    fake = FakeClient([make_response(content="   ")])
    monkeypatch.setattr(agent, "client", fake)

    answer = agent.run_agent("What can you do?")

    assert answer == agent.EMPTY_REPLY_MESSAGE


def test_agent_handles_unexpected_error(monkeypatch):
    fake = FakeClient([ValueError("strange error")])
    monkeypatch.setattr(agent, "client", fake)

    answer = agent.run_agent("What can you do?")

    assert answer == agent.UNEXPECTED_ERROR_MESSAGE


def test_agent_rejects_too_long_question(monkeypatch):
    fake = FakeClient([])
    monkeypatch.setattr(agent, "client", fake)

    answer = agent.run_agent("a" * 501)

    assert answer.startswith("Your question is too long")
    assert len(fake.requests) == 0


def fail_if_input_is_called(prompt=""):
    raise AssertionError("The chat must not start")


def test_main_stops_when_api_key_is_missing(monkeypatch, capsys):
    monkeypatch.setenv("LLM_API_KEY", "")
    monkeypatch.setattr(agent, "MODEL", "gpt-5.6-luna")
    monkeypatch.setattr("builtins.input", fail_if_input_is_called)

    agent.main()

    assert agent.MISSING_KEY_MESSAGE in capsys.readouterr().out


def test_main_stops_when_model_is_missing(monkeypatch, capsys):
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setattr(agent, "MODEL", "")
    monkeypatch.setattr("builtins.input", fail_if_input_is_called)

    agent.main()

    assert agent.MISSING_MODEL_MESSAGE in capsys.readouterr().out


def test_agent_sends_previous_question_to_model(monkeypatch):
    fake = FakeClient([
        make_response(content="You spent 51100 KZT on food in October 2026."),
        make_response(content="You spent 45400 KZT on food in September 2026."),
    ])
    monkeypatch.setattr(agent, "client", fake)
    history = []

    agent.run_agent("How much did I spend on food in October?", history)
    answer = agent.run_agent("And in September?", history)

    assert answer == "You spent 45400 KZT on food in September 2026."
    sent = fake.requests[1]["messages"]
    assert sent[1] == {"role": "user", "content": "How much did I spend on food in October?"}
    assert sent[2] == {"role": "assistant", "content": "You spent 51100 KZT on food in October 2026."}
    assert sent[3] == {"role": "user", "content": "And in September?"}
    assert len(history) == 4


def test_history_keeps_only_last_pairs(monkeypatch):
    total = agent.MAX_HISTORY_PAIRS + 1
    fake = FakeClient([make_response(content=f"Answer {i}") for i in range(total)])
    monkeypatch.setattr(agent, "client", fake)
    history = []

    for i in range(total):
        agent.run_agent(f"Question {i}", history)

    assert len(history) == agent.MAX_HISTORY_PAIRS * 2
    assert history[0] == {"role": "user", "content": "Question 1"}
    assert history[-1] == {"role": "assistant", "content": f"Answer {total - 1}"}


def test_error_answer_is_not_saved_in_history(monkeypatch):
    fake = FakeClient([make_response(content="   ")])
    monkeypatch.setattr(agent, "client", fake)
    history = []

    answer = agent.run_agent("What can you do?", history)

    assert answer == agent.EMPTY_REPLY_MESSAGE
    assert history == []