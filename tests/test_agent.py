import json
import os
from types import SimpleNamespace

os.environ.setdefault("LLM_API_KEY", "test-key")

import agent


def make_response(content=None, tool_calls=None):
    message = SimpleNamespace(content=content, tool_calls=tool_calls)
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def make_tool_call(name, args):
    function = SimpleNamespace(name=name, arguments=json.dumps(args))
    return SimpleNamespace(id="call_1", type="function", function=function)


class FakeClient:
    def __init__(self, responses):
        self.responses = responses
        self.requests = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **kwargs):
        self.requests.append(kwargs)
        return self.responses.pop(0)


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