# Semester Week 16 Progress Report

## Completed Work

This week was about evaluation and improvement. I tested Finly, found the failures, fixed them and tested again.

- **Evaluation (first run).** I ran the test suite and 16 manual tests with the real model `gpt-5.6-luna`. I wrote all results in `reports/evaluation.md`: a table with requirement, input, expected, actual, Pass/Fail and evidence. Result: 12 Pass, 1 Pass by chance, 3 Fail.
- **Failure analysis.** I found three problems:
  1. Total for a whole month was wrong: Finly said 263,150 KZT, the correct total is 289,540 KZT. The model added 49 numbers itself, because `calculate_total` needed a category.
  2. With an empty API key, the program crashed at start with a Python traceback. With an empty model name or a wrong key, the message was misleading ("the AI service is not available").
  3. Finly had no memory. The follow-up "And in September?" was answered correctly only by chance.
- **Fix 1 — settings check** (`src/agent.py`). New function `check_config()` checks `LLM_API_KEY` and `LLM_MODEL` at start. If a value is empty, Finly shows a clear message and the chat does not start. The OpenAI client is now created by `get_client()` only when it is needed, not at import. A wrong key (`AuthenticationError`) now gives its own message: "Please check LLM_API_KEY".
- **Fix 2 — total for all categories** (`src/tools.py`, `src/validators.py`). `category` is now optional in `calculate_total`. Without a category, the tool returns the total for all categories in the month. I also added to the system prompt: "Never add up amounts yourself. For any total, call calculate_total."
- **Fix 3 — short conversation memory** (`src/agent.py`). Finly keeps the last 5 question–answer pairs (`MAX_HISTORY_PAIRS = 5`) and sends them to the model with the new question. Only text is saved. Error answers are not saved.
- **Tests.** From 21 to 27 tests. New tests: missing key, missing model, total for all categories, previous question is sent to the model, history keeps only 5 pairs, error answer is not saved. One test changed: a wrong key now gives `AUTH_ERROR_MESSAGE`.
- **Evaluation (second run).** I ran all tests again (27 passed) and repeated the failed manual tests. All failures are fixed.
- **Documentation.** I updated `SETUP.md`: settings messages, how to run the tests, how Finly works, tables of files, tools and error handling, an example with memory, and limitations.

## Important Commits

- `d68e38b` — Add evaluation report: first test run — https://github.com/KALDYBAKYZY/css4007-ai-agents-final/commit/d68e38b
- `a5d3632` — Add config check at startup — https://github.com/KALDYBAKYZY/css4007-ai-agents-final/commit/a5d3632
- `8f32e7f` — Allow calculate_total without category — https://github.com/KALDYBAKYZY/css4007-ai-agents-final/commit/8f32e7f
- `83cdc72` — Add short conversation memory — https://github.com/KALDYBAKYZY/css4007-ai-agents-final/commit/83cdc72
- `165ca98` — Update evaluation results and setup docs — https://github.com/KALDYBAKYZY/css4007-ai-agents-final/commit/165ca98

## Current Functionality

Architecture now:

```
User Request -> Config Check -> Input Validation -> LLM (prompt + last 5 pairs, with retry) -> Tool Selection -> Argument Validation -> Tool Execution -> Log -> LLM -> (more tools or) Answer -> Memory
```

Finly can do everything from Week 15. New this week:

| Situation | Before | Now |
|---|---|---|
| "How much did I spend in October in total?" | Model added the numbers: 263,150 KZT (wrong) | `calculate_total({'month': '2026-10'})` → 289,540 KZT |
| "And in September?" after a transport question | No memory, the model guessed the category | Uses the previous question: transport, 7,220 KZT |
| Empty `LLM_API_KEY` | Crash with a traceback | "LLM_API_KEY is missing..." |
| Empty `LLM_MODEL` | "AI service is not available" | "LLM_MODEL is missing..." |
| Wrong API key | "Please try again later" | "The API key is not valid. Please check LLM_API_KEY..." |

Real run with `gpt-5.6-luna` after the fixes:

```
You: How much did I spend on transport in October?
[tool] calculate_total({'month': '2026-10', 'category': 'transport'}) -> {'category': 'transport', 'month': '2026-10', 'total': 10460, 'transaction_count': 18}
Finly: You spent **10,460 KZT** on transport in October 2026.
You: And in September?
[tool] calculate_total({'category': 'transport', 'month': '2026-09'}) -> {'category': 'transport', 'month': '2026-09', 'total': 7220, 'transaction_count': 14}
Finly: You spent **7,220 KZT** on transport in September 2026.
You: How much did I spend in October in total?
[tool] calculate_total({'month': '2026-10'}) -> {'category': None, 'month': '2026-10', 'total': 289540, 'transaction_count': 49}
Finly: You spent **289,540 KZT** in total in October 2026.
```

Test results: `pytest -v` — **27 passed**. Full results are in `reports/evaluation.md`.

## Problems Encountered

- The model gave a wrong total for a whole month. It looked correct, so this mistake is easy to miss without checking the numbers by hand.
- The follow-up question passed in the first run, but by chance. The test result was correct, but the reason was wrong.
- The OpenAI client was created when `agent.py` was imported. So my error handling could not catch a missing key.
- After moving the client into a function, the tests still had to use the fake client.
- In the first evaluation commit, I forgot to paste the `pytest -v` output into `evaluation.md`.
- While I tested, I typed the next question before Finly answered. The console output was mixed, but the answers were correct.

## Solutions

- I checked every number from the manual tests against the mock data. I made `category` optional in `calculate_total`, so the tool does the sum, not the model.
- I made a stronger memory test: a transport question first, then "And in September?". Now the model must use the previous question. It answered about transport, not food.
- `client = None` at start, and `get_client()` creates the client only when it is needed. `check_config()` runs in `main()` before the chat.
- `get_client()` returns the existing client, so `monkeypatch.setattr(agent, "client", fake)` still works in the tests.
- In the second evaluation commit, I wrote where the first-run test result is (Week 15 report, the same code) and added the full output of the second run.

## What I Learned

- Passing tests do not mean the agent is correct. I must check the real answers against the data.
- A correct answer can still be "pass by chance". A good test must make a wrong reason give a wrong answer.
- LLMs are bad at long additions. Calculations must be done by tools, and the prompt should say it clearly.
- Code that runs at import time cannot be protected by error handling inside functions.
- Conversation memory is just a list of previous messages sent with each request. It must have a limit, and error answers should not be saved.
- Evaluation is a cycle: test → find failures → fix → test again.

## Next Week

- Week 17 (21–22 December) — final submission and defense.
- Ask the professor if I can replace the instructor text in `README.md` with the Finly description, and write the final README.
- Complete `reports/final-report.md` with the final commit hash and the statement about AI coding assistants.
- Prepare the demonstration: architecture explanation, normal questions, error cases, and practice for unseen questions.