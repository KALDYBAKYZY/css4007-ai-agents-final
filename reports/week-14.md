# Semester Week 14 Progress Report

## Completed Work

- Added argument validation for tools: `validate_tool_args(tool_name, args)` in `src/validators.py`. It checks:
  - the tool name is known;
  - the arguments are a JSON object;
  - there are no extra arguments and no missing arguments;
  - every value is a string;
  - the month has the format `YYYY-MM`;
  - the category is in the list.
- Changed `execute_tool` in `src/tools.py`:
  - it validates the arguments before the tool runs;
  - it runs the tool inside `try / except`, so a crashed tool returns `{"error": "..."}` and the program does not stop.
- For an unknown category, the error now has the list of valid categories.
- Wrote `log_tool_call` in `src/logger.py`. Every tool call (success or error) is saved as one JSON line in `logs/tool_calls.log`: time, tool name, arguments, result, error. The `logs/` folder is in `.gitignore`.
- Changed `run_agent` in `src/agent.py` to a loop (`MAX_STEPS = 5`). The model can call tools, see the results, and call more tools. When it does not need a tool, it writes the final answer. If 5 steps are not enough, Finly shows a safe message.
- Added error handling in the agent:
  - invalid JSON in tool arguments → an error is sent back to the model and saved in the log;
  - API error (`OpenAIError`: no internet, wrong key, rate limit) → Finly shows a short message, and the chat continues.
- Changed `main()` to a chat loop: many questions in one run, `exit` to stop.
- Fixed a problem with unavailable data (see Problems Encountered).

## Important Commits

- `29b4f90` — Add tool argument validation and tool error handling — https://github.com/KALDYBAKYZY/css4007-ai-agents-final/commit/29b4f90
- `0cd544a` — Add tool call logging to logs/tool_calls.log — https://github.com/KALDYBAKYZY/css4007-ai-agents-final/commit/0cd544a
- `286964a` — Add multi-step tool loop, API error handling, and chat loop — https://github.com/KALDYBAKYZY/css4007-ai-agents-final/commit/286964a
- `9485266` — Fix unavailable data: always call tools for any month — https://github.com/KALDYBAKYZY/css4007-ai-agents-final/commit/9485266

## Current Functionality

Architecture now:

```
User Request -> LLM (with tool schemas) -> Tool Selection -> Argument Validation -> Tool Execution -> Log -> LLM -> (more tools or) Answer
```

The workflow is a loop of up to 5 steps. The LLM chooses the tools. The code does not use keyword matching.

Real runs with `gpt-5.6-luna` (`python src/agent.py`), all in one chat session:

**1. Spending question → `calculate_total`**

```
You: How much did I spend on food in October?
[tool] calculate_total({'category': 'food', 'month': '2026-10'}) -> {'category': 'food', 'month': '2026-10', 'total': 51100, 'transaction_count': 12}
Finly: You spent **51,100 KZT** on food in **October 2026**.
```

**2. Budget question → two tools: `calculate_total` + `get_budget`**

```
You: Did I go over my transport budget in October 2026?
[tool] calculate_total({'category': 'transport', 'month': '2026-10'}) -> {'category': 'transport', 'month': '2026-10', 'total': 10460, 'transaction_count': 18}
[tool] get_budget({'category': 'transport'}) -> {'category': 'transport', 'monthly_limit': 12000}
Finly: No. In October 2026, you spent **10,460 KZT** on transport against a budget of **12,000 KZT**, leaving **1,540 KZT**.
```

**3. Unknown category → list of valid categories**

```
You: How much did I spend on pets in October?
Finly: "Pets" isn't a supported spending category. Available categories are: food, transport, rent, utilities, phone, entertainment, subscriptions, education, shopping, and health.
```

**4. Month with no data → tool error, no invented number (after the fix)**

```
You: How much did I spend in March 2020?
[tool] get_transactions({'month': '2020-03'}) -> {'error': 'No data for 2020-03.'}
Finly: There is no spending data available for March 2020.
```

**5. General question → no tool**

```
You: What can you help me with?
Finly: I can help you with:
- Checking transactions for a month
- Calculating spending by category
- Comparing your spending with your budget
- Checking your budget limit for categories like food, transport, rent, shopping, and more
- Explaining your spending in KZT
...
You: exit
Finly: Bye!
```
**6. API error → safe message, the chat continues**

I put a wrong API key in `.env` to test this:

```
You: How much did I spend on food in October?
[api error] AuthenticationError
Finly: Sorry, the AI service is not available now. Please try again later.
You:
```

The program did not crash. The chat showed `You:` again. After the test, I put the correct key back.

**Log file** (`logs/tool_calls.log`, last lines):

```
{"time": "2026-12-02T21:45:11", "tool": "get_transactions", "args": {"month": "2020-03"}, "result": null, "error": "No data for 2020-03."}
{"time": "2026-12-02T21:45:39", "tool": "calculate_total", "args": {"category": "food", "month": "2026-10"}, "result": {"category": "food", "month": "2026-10", "total": 51100, "transaction_count": 12}, "error": null}
```

The log has no API key.

Test result: `pytest` → `7 passed`. I did not add new tests this week. New tests are planned for Week 15.

## Problems Encountered

- Question 4 (`March 2020`) failed in the first real run. The model did not call a tool. It invented a rule: "I can only retrieve spending data for 2026 and later". It also used a Russian word ("март") in the answer.
- After the first prompt change, the model still did not call a tool. It said "no year was specified", but the user gave the year 2020.
- The reason: the system prompt said "If the user does not give a year, use 2026", and the month example in the tool schema was only `2026-10`. The model understood this as "there is data only for 2026".
- Before this week, one wrong argument or one crashed tool could stop the whole program. An API error also stopped the program.

## Solutions

- I changed the system prompt in `src/agent.py`:
  - "Always answer in English."
  - "For every question about spending, transactions, or budgets, call a tool."
  - "You do not know which months have data. Only the tool knows."
  - "If the user gives a year, use exactly that year, even if it is old."
- I changed the month description in the tool schema (`MONTH_SCHEMA` in `src/tools.py`) to: "Any month in the format YYYY-MM, for example 2020-03 or 2026-10. The tool returns an error if there is no data for this month."
- After this fix, the model called `get_transactions`, got `No data for 2020-03`, and answered correctly. I checked again that question 1 still gives `51,100 KZT`.
- All tool errors now return `{"error": "..."}`. The error goes back to the model, and the model explains it to the user.

## What I Learned

- A tool-calling agent needs a loop. One question can need several steps, and the model decides when it is done.
- A step limit (`MAX_STEPS`) protects the program from an endless loop.
- The model can produce bad arguments, so the code must check them before running a tool. Errors should go back to the model as data, not crash the program.
- The model reads the system prompt and the tool schema very carefully. One unclear line ("use 2026") made it invent a rule. Examples in the schema change the model's behavior.
- A log file shows what the agent really did. It helps to find problems.

## Next Week

- Week 15 — reliability and guardrails.
- Add tests to reach 8–10+ tests: argument validation, tool error, invalid JSON, step limit, API error, logging (no API key in the log).
- Test more edge cases (empty input, strange months, mixed case categories).
- Maybe add a retry for temporary API errors.