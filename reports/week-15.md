# Semester Week 15 Progress Report

## Completed Work

- Fixed a mistake from Week 14. The new month description in `MONTH_SCHEMA` (`src/tools.py`) was written in the Week 14 report, but it was not in the commit. I committed it this week.
- Added failure handling in `src/agent.py`:
  - **Retry for temporary API errors.** New function `ask_model(messages)`. If the error is temporary (`APIConnectionError`, `APITimeoutError`, `RateLimitError`, `InternalServerError`), Finly tries again. There are 3 attempts in total (`MAX_ATTEMPTS = 3`) with a 1-second pause (`RETRY_DELAY = 1`). After 3 failed attempts, Finly shows a safe message.
  - A wrong API key (`AuthenticationError`) is **not** retried, because a retry cannot fix it.
  - I set `max_retries=0` in the OpenAI client. Now only my code controls the retries, and the number of attempts is clear.
  - **Empty model reply.** If the model returns an empty text, Finly says: "Sorry, I could not answer. Please try again."
  - **Unexpected error.** `run_agent` now catches any other error. Finly shows "Sorry, something went wrong. Please try again." and the chat continues.
- Improved validation:
  - New function `validate_user_message(message)` in `src/validators.py`. It rejects an empty question and a question longer than 500 characters (`MAX_MESSAGE_LENGTH`). In this case, Finly does not call the API.
- Expanded test coverage from 7 to 21 tests. New tests:
  - `test_validators.py`: wrong tool arguments (unknown tool, not a JSON object, extra argument, missing argument, not a string); empty and too long questions.
  - `test_tools.py`: month without data; category with spaces and upper case; a crashed tool returns an error.
  - `test_agent.py`: invalid JSON in tool arguments; step limit (`MAX_STEPS`); retry after a temporary API error; safe message when the API keeps failing; no retry for a wrong API key; empty model reply; unexpected error; too long question.
  - `test_logger.py` (new file): a tool call is written to the log, and the log has no API key.

## Important Commits

- `68c9765` — Add API retry, empty reply and unexpected error handling — https://github.com/KALDYBAKYZY/css4007-ai-agents-final/commit/68c9765
- `c0b345a` — Fix: commit missing MONTH_SCHEMA change from week 14 — https://github.com/KALDYBAKYZY/css4007-ai-agents-final/commit/c0b345a
- `904bf32` — Add user message validation — https://github.com/KALDYBAKYZY/css4007-ai-agents-final/commit/904bf32
- `5deff21` — Add reliability tests for validation, tools, agent and logging — https://github.com/KALDYBAKYZY/css4007-ai-agents-final/commit/5deff21

## Current Functionality

Architecture now:

```
User Request -> Input Validation -> LLM (with retry) -> Tool Selection -> Argument Validation -> Tool Execution -> Log -> LLM -> (more tools or) Answer
```

Finly can do everything from Week 14. It is also more reliable:

| Situation | What Finly does |
|---|---|
| No internet / timeout / rate limit | Tries again (3 attempts), then shows a safe message |
| Wrong API key | Shows a safe message at once, no retry |
| Empty model reply | Shows "Sorry, I could not answer. Please try again." |
| Any other error in the agent | Shows a safe message, the chat continues |
| Question longer than 500 characters | Says the question is too long, does not call the API |
| Invalid JSON in tool arguments | Sends the error back to the model, writes it in the log |
| Model calls tools too many times | Stops after 5 steps with a safe message |

**Test results** (`pytest -v`):

```
============================== test session starts ==============================
platform darwin -- Python 3.14.5, pytest-9.2.0, pluggy-1.7.0 -- /Users/gulnazzhaiylgan/css4007-ai-agents-final/.venv/bin/python3.14
cachedir: .pytest_cache
rootdir: /Users/gulnazzhaiylgan/css4007-ai-agents-final
configfile: pytest.ini
plugins: anyio-4.16.0
collected 21 items

tests/test_agent.py::test_agent_runs_selected_tool PASSED [  4%]
tests/test_agent.py::test_agent_answers_without_tool PASSED [  9%]
tests/test_agent.py::test_invalid_json_arguments_go_back_to_model PASSED [ 14%]
tests/test_agent.py::test_agent_stops_after_max_steps PASSED [ 19%]
tests/test_agent.py::test_agent_retries_temporary_api_error PASSED [ 23%]
tests/test_agent.py::test_agent_gives_safe_message_when_api_keeps_failing PASSED [ 28%]
tests/test_agent.py::test_agent_does_not_retry_wrong_api_key PASSED [ 33%]
tests/test_agent.py::test_agent_handles_empty_model_reply PASSED [ 38%]
tests/test_agent.py::test_agent_handles_unexpected_error PASSED [ 42%]
tests/test_agent.py::test_agent_rejects_too_long_question PASSED [ 47%]
tests/test_logger.py::test_tool_call_is_logged_without_api_key PASSED [ 52%]
tests/test_tools.py::test_calculate_total_food_october PASSED [ 57%]
tests/test_tools.py::test_get_budget_unknown_category PASSED [ 61%]
tests/test_tools.py::test_get_transactions_month_without_data PASSED [ 66%]
tests/test_tools.py::test_category_with_spaces_and_upper_case PASSED [ 71%]
tests/test_tools.py::test_execute_tool_returns_error_when_tool_crashes PASSED [ 76%]
tests/test_validators.py::test_validate_month_accepts_correct_month PASSED [ 80%]
tests/test_validators.py::test_validate_month_rejects_wrong_month PASSED [ 85%]
tests/test_validators.py::test_validate_category PASSED [ 90%]
tests/test_validators.py::test_validate_tool_args_rejects_bad_args PASSED [ 95%]
tests/test_validators.py::test_validate_user_message PASSED [100%]

============================== 21 passed in 0.40s ==============================
```

**Real run with `gpt-5.6-luna`** (`python src/agent.py`):

```
Finly: Hi! Ask me about your spending and budgets. Type 'exit' to quit.
You: How much did I spend on food in October?
[tool] calculate_total({'category': 'food', 'month': '2026-10'}) -> {'category': 'food', 'month': '2026-10', 'total': 51100, 'transaction_count': 12}
Finly: You spent **51,100 KZT** on food in **October 2026**.
You: How much did I spend in March 2020?
[tool] get_transactions({'month': '2020-03'}) -> {'error': 'No data for 2020-03.'}
Finly: I don’t have any spending data for March 2020.
You: How much did I spend on food in October? How much did I spend on food in October? ... (533 characters)
Finly: Your question is too long. Please use at most 500 characters.
You: exit
Finly: Bye!
```

In the report, I shortened the long question. In the real run, it was the sentence "How much did I spend on food in October?" 13 times (533 characters).

Results:
- The food question still gives the correct total: **51,100 KZT**.
- For March 2020, the model calls `get_transactions`, gets "No data", and does not invent a number. The `MONTH_SCHEMA` fix works.
- The too long question is stopped before the API call. There is no `[tool]` line and no request to the model.

## Problems Encountered

- The Week 14 report described a change in `MONTH_SCHEMA`, but this change was not in the Week 14 commit. The code on GitHub was different from the report.
- The OpenAI client already has its own automatic retries (`max_retries=2` by default). With my own retry, one question could make up to 9 requests.
- A test for a temporary API error would wait 1 second for each retry, so the tests would be slow.
- To test API errors, I needed real OpenAI error objects. They need a request object from the `httpx2` library (a dependency of `openai`), not from `httpx`.

## Solutions

- I committed the missing `MONTH_SCHEMA` change as a separate fix commit.
- I set `max_retries=0` in the OpenAI client. Now my `ask_model` function is the only place with retries.
- In the tests, I set `RETRY_DELAY` to 0 with `monkeypatch`. The tests are fast.
- The fake client in `test_agent.py` can now raise an error instead of returning a response. I create the errors with `httpx2.Request` and `httpx2.Response`.
- Tests that write to the log use a temporary file (`tmp_path`), so they do not change my real `logs/tool_calls.log`.

## What I Learned

- Some API errors are temporary (network, rate limit, server error). A retry can help with them. Other errors (wrong key) are permanent, and a retry only wastes time.
- A library can already have hidden retries. I need to know about them to control the total number of requests.
- It is better to check the user input before calling the API. This saves money and time.
- A fake LLM client lets me test errors that are hard to make with the real API: empty reply, endless tool calls, network errors.
- `monkeypatch` and `tmp_path` in pytest help to change settings and files only for one test.
- I must check `git status` before each commit, so that the commit has all my changes.

## Next Week

- Week 16 — evaluation and improvement.
- Run the full test suite and record the results.
- Do the guardrail challenge: try strange and wrong requests with the real model.
- Check by hand that the final answers match the tool results.
- Fix the problems that I find and update the documentation.