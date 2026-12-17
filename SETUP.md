# Finly — Setup and Run

Finly is a personal finance assistant agent for students (CSS 4007 final project, level C).

## Requirements

- Python 3.10 or later
- An OpenAI API key

## Install

1. Clone the repository:

```bash
git clone https://github.com/KALDYBAKYZY/css4007-ai-agents-final.git
cd css4007-ai-agents-final
```

2. Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows use `.venv\Scripts\activate`.

3. Install the dependencies:

```bash
pip install -r requirements.txt
```

## Configure

1. Copy the example file:

```bash
cp .env.example .env
```

2. Open `.env` and fill in your values:

```text
LLM_API_KEY=your-openai-api-key
LLM_MODEL=gpt-5.6-luna
```

The `.env` file is in `.gitignore`. Never commit your API key.

Finly checks these settings at start. If a value is empty, Finly shows a clear message and stops:

```text
Finly: LLM_API_KEY is missing. Please add your API key to the .env file.
Finly: LLM_MODEL is missing. Please add the model name to the .env file, for example gpt-5.6-luna.
```

If the key is wrong, Finly says: "Sorry, the API key is not valid. Please check LLM_API_KEY in the .env file."

## Run

From the project folder:

```bash
python src/agent.py
```

Type a question and press Enter. Finly sends it to the model and prints the answer.

Type `exit` or press `Ctrl+C` to quit.

Example:

```text
You: How much did I spend on transport in October?
[tool] calculate_total({'month': '2026-10', 'category': 'transport'}) -> {'category': 'transport', 'month': '2026-10', 'total': 10460, 'transaction_count': 18}
Finly: You spent 10,460 KZT on transport in October 2026.
You: And in September?
[tool] calculate_total({'category': 'transport', 'month': '2026-09'}) -> {'category': 'transport', 'month': '2026-09', 'total': 7220, 'transaction_count': 14}
Finly: You spent 7,220 KZT on transport in September 2026.
```

The `[tool]` lines show which tool the model called, with the arguments and the result.

More example questions:

- `Hello! What can you do?` (no tool)
- `Show my transactions for September 2026.`
- `How much did I spend in October in total?`
- `What is my budget for food?`
- `Did I go over my food budget in October?`

## Run the Tests

```bash
pytest -v
```

There are 27 tests. The agent tests use a fake LLM client, so they do not need an API key or internet.

Test results and the evaluation are in [reports/evaluation.md](reports/evaluation.md).

## How Finly Works

```text
User question
  -> input check (empty or longer than 500 characters)
  -> LLM (system prompt + last 5 question-answer pairs + new question)
  -> the LLM chooses a tool
  -> tool argument check
  -> tool runs on the mock data
  -> log to logs/tool_calls.log
  -> the tool result goes back to the LLM
  -> more tools (at most 5 steps) or the final answer
```

Files:

| File | What it does |
|---|---|
| `src/agent.py` | Chat loop, settings check, calls to the model, retries, memory |
| `src/tools.py` | The tools and their schemas for the model |
| `src/validators.py` | Checks for month, category, tool arguments and the user question |
| `src/logger.py` | Writes every tool call to `logs/tool_calls.log` |
| `data/transactions.json` | Mock transactions for September and October 2026 |
| `data/budgets.json` | Monthly budget for each category |

Tools the model can call:

| Tool | Arguments | Result |
|---|---|---|
| `get_transactions` | `month` (required), `category` (optional) | List of transactions |
| `calculate_total` | `month` (required), `category` (optional) | Total in KZT. Without a category: total for all categories |
| `get_budget` | `category` (required) | Monthly budget limit in KZT |

Categories: food, transport, rent, utilities, phone, entertainment, subscriptions, education, shopping, health.

## Error Handling

| Situation | What Finly does |
|---|---|
| Empty `LLM_API_KEY` or `LLM_MODEL` | Clear message at start, the chat does not start |
| Wrong API key | Message about the key, no retry |
| No internet, timeout, rate limit, server error | Tries 3 times, then a safe message |
| Empty model reply | "Sorry, I could not answer. Please try again." |
| Question longer than 500 characters | "Your question is too long", no API call |
| Unknown category, wrong month, month without data | The tool returns an error, Finly explains it |
| Invalid tool arguments | The error goes back to the model and to the log |
| Too many tool calls | Stops after 5 steps with a safe message |

## Limitations

- Mock data only for September and October 2026.
- Memory lives only while the chat is open (last 5 question-answer pairs).
- Finly only reads data. It cannot change transactions or budgets.