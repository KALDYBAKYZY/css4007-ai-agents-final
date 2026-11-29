# Semester Week 13 Progress Report

## Completed Work

- Added tool schemas in `src/tools.py` (`TOOL_SCHEMAS`). They describe the 3 tools for the OpenAI API: name, description, and arguments.
  - The `category` argument has a fixed list (`enum`) of the 10 categories.
  - The `month` argument has the format `YYYY-MM`.
- Added `TOOL_FUNCTIONS` in `src/tools.py`. It connects a tool name to the real Python function.
- Added `execute_tool(name, args)` in `src/tools.py`. It finds the function and runs it. For an unknown tool name it returns `{"error": "..."}`.
- Connected the tools to the LLM in `src/agent.py`:
  - Added a system prompt for Finly.
  - Added `run_agent(message)`. It sends the question and the tool schemas to the model. The model decides if it needs a tool and which one.
  - The code runs every tool that the model chose and sends the results back to the model. The model writes the final answer from these results.
  - When a tool runs, the terminal shows a `[tool]` line with the tool name, the arguments, and the result.
- Fixed an API error with `gpt-5.6-luna` and tool calling (see Problems Encountered).
- Added 2 agent tests in `tests/test_agent.py` with a fake LLM client (no API key, no internet).

## Important Commits

- `903ed5f` — Add tool schemas and tool registry — https://github.com/KALDYBAKYZY/css4007-ai-agents-final/commit/903ed5f
- `146d83b` — Connect tools to the LLM with tool calling — https://github.com/KALDYBAKYZY/css4007-ai-agents-final/commit/146d83b
- `045ca03` — Add agent tests with a fake LLM client — https://github.com/KALDYBAKYZY/css4007-ai-agents-final/commit/045ca03
- `66c45ba` — Fix tool calling: set reasoning_effort to none for gpt-5.6-luna (first request) — https://github.com/KALDYBAKYZY/css4007-ai-agents-final/commit/66c45ba
- `d8d8057` — Fix tool calling: set reasoning_effort to none for gpt-5.6-luna part2 (second request) — https://github.com/KALDYBAKYZY/css4007-ai-agents-final/commit/d8d8057
- `8aa7f60` — Add week 13 report — https://github.com/KALDYBAKYZY/css4007-ai-agents-final/commit/8aa7f60

## Current Functionality

Architecture now:

```
User Request -> LLM (with tool schemas) -> Tool Selection -> Tool Execution -> LLM -> Answer
```

The LLM chooses the tool. The code does not use keyword matching. The workflow has one round: the model can choose one or more tools, the code runs them, and then the model gives the final answer.

Real runs with `gpt-5.6-luna` (`python src/agent.py`):

**1. Spending question → `calculate_total`**

```
You: How much did I spend on food in October?
[tool] calculate_total({'category': 'food', 'month': '2026-10'}) -> {'category': 'food', 'month': '2026-10', 'total': 51100, 'transaction_count': 12}
Finly: You spent **51,100 KZT** on food in October 2026.
```

The user did not give a year. The model used 2026, as the system prompt says.

**2. Budget question → two tools: `calculate_total` + `get_budget`**

```
You: Did I go over my transport budget in October 2026?
[tool] calculate_total({'category': 'transport', 'month': '2026-10'}) -> {'category': 'transport', 'month': '2026-10', 'total': 10460, 'transaction_count': 18}
[tool] get_budget({'category': 'transport'}) -> {'category': 'transport', 'monthly_limit': 12000}
Finly: No. You spent **10,460 KZT** on transport in October 2026, against a budget of **12,000 KZT**. You were **1,540 KZT under budget**.
```

The model chose two tools for one question. The numbers in the answer are the same as in the tool results.

**3. General question → no tool**

```
You: What can you help me with?
Finly: I can help you with:

- Checking your spending by category and month
- Listing transactions
- Comparing spending with your budget
- Checking your budget limits
- Identifying where you may be overspending
- Answering general personal-finance questions for students

I'll use KZT and the month format `YYYY-MM`.
```

No `[tool]` line, so no tool was called.

**4. Unknown category → no tool, no invented number**

```
You: How much did I spend on pets in October?
Finly: I can't calculate that because "pets" isn't one of the available spending categories.
```

The model saw that `pets` is not in the category list of the schema. It did not call a tool and did not invent a number.

Test result: `pytest` → `7 passed` (5 old tests + 2 new tests).

| New test | What it checks |
|---|---|
| `test_agent_runs_selected_tool` | The fake model chooses `calculate_total`. The real tool runs, and the result `51100` is sent back to the model. The agent returns the final answer. |
| `test_agent_answers_without_tool` | The fake model answers without a tool. The agent returns the answer after one request. |

## Problems Encountered

- The first real run failed with this error:
  `Error code: 400 - Function tools with reasoning_effort are not supported for gpt-5.6-luna in /v1/chat/completions.`
  `gpt-5.6-luna` uses reasoning by default. In the Chat Completions API it cannot use reasoning and function tools at the same time.
- The tests import `agent.py`. `agent.py` creates the OpenAI client when it loads, and the client needs an API key. Without a key, the tests would fail.
- After the model chooses a tool, the code must send back two things: the model's message with `tool_calls`, and a `tool` message with the same `tool_call_id`. Without them, the second request does not work.

## Solutions

- I added `reasoning_effort="none"` to both requests. The error message suggested this fix. I kept the same model, `gpt-5.6-luna`, as I planned in the proposal.
- In `tests/test_agent.py` I set a fake `LLM_API_KEY` before the import. The tests replace `agent.client` with a fake client, so they never call the real API.
- I add the model's message to `messages`, and then one `tool` message for each tool call, with its `tool_call_id`.
- In the second request I use `tool_choice="none"`. This way the model must write the final answer and cannot ask for a new tool. Multi-step tool calls are planned for Week 14.

## What I Learned

- How function calling (tool calling) works: the model does not run code. It only returns the tool name and the arguments in JSON. My code runs the tool and sends the result back.
- A tool schema is a JSON Schema. A good description and an `enum` help the model choose the right tool and the right arguments.
- One question can need more than one tool (spending + budget).
- Model settings can change what the API allows. Here, reasoning and tools did not work together in Chat Completions.
- How to test an LLM agent without the API: replace the client with a fake one that returns prepared answers.

## Next Week

- Make the full tool-calling workflow: a loop, so the model can call tools in several steps.
- Add tool error handling: invalid JSON arguments, wrong or missing arguments, a tool that crashes, API errors.
- Save tool calls in a log file (`logger.py`, `logs/tool_calls.log`).
- Make a chat loop in `main()` (many questions, `exit` to stop).
- For an unknown category, show the list of valid categories to the user.