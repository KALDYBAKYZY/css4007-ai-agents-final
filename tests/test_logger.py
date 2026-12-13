import json
import os

import logger
from tools import execute_tool


def test_tool_call_is_logged_without_api_key(monkeypatch, tmp_path):
    log_file = tmp_path / "tool_calls.log"
    monkeypatch.setattr(logger, "LOG_FILE", log_file)
    monkeypatch.setenv("LLM_API_KEY", "sk-secret-test-key")

    execute_tool("calculate_total", {"category": "food", "month": "2026-10"})
    execute_tool("get_budget", {"category": "pizza"})

    text = log_file.read_text(encoding="utf-8")
    lines = [json.loads(line) for line in text.splitlines()]

    assert len(lines) == 2
    assert lines[0]["tool"] == "calculate_total"
    assert lines[0]["result"]["total"] == 51100
    assert lines[1]["error"].startswith("Unknown category")
    assert os.environ["LLM_API_KEY"] not in text
