import json
import os
import time

from dotenv import load_dotenv
from openai import APIConnectionError, InternalServerError, OpenAI, OpenAIError, RateLimitError

from logger import log_tool_call
from tools import TOOL_SCHEMAS, execute_tool
from validators import validate_user_message

load_dotenv()

client = OpenAI(api_key=os.getenv("LLM_API_KEY"), max_retries=0)
MODEL = os.getenv("LLM_MODEL")

MAX_STEPS = 5
MAX_ATTEMPTS = 3
RETRY_DELAY = 1
TEMPORARY_ERRORS = (APIConnectionError, RateLimitError, InternalServerError)

API_ERROR_MESSAGE = "Sorry, the AI service is not available now. Please try again later."
STEP_LIMIT_MESSAGE = "Sorry, I could not finish this request. Please try a simpler question."
EMPTY_REPLY_MESSAGE = "Sorry, I could not answer. Please try again."
UNEXPECTED_ERROR_MESSAGE = "Sorry, something went wrong. Please try again."

SYSTEM_PROMPT = (
    "You are Finly, a personal finance assistant for students. "
    "Always answer in English. "
    "Use the tools to get spending and budget data. "
    "For every question about spending, transactions, or budgets, call a tool. "
    "You do not know which months have data. Only the tool knows. "
    "If the user gives a year, use exactly that year, even if it is old. "
    "If the user does not give a year, use 2026. "
    "Answer only from the tool results. Never invent numbers or rules. "
    "The currency is KZT. Months use the format YYYY-MM. "
    "If a tool returns an error, explain it to the user in simple words. "
    "If the error has a list of valid categories, show this list to the user. "
    "If the question does not need data, answer without tools."
)

def parse_arguments(text):
    try:
        return json.loads(text or "{}")
    except json.JSONDecodeError:
        return None


def run_tool_call(tool_call):
    name = tool_call.function.name
    args = parse_arguments(tool_call.function.arguments)

    if args is None:
        result = {"error": "The tool arguments are not valid JSON."}
        log_tool_call(name, tool_call.function.arguments, error=result["error"])
    else:
        result = execute_tool(name, args)

    shown = args if args is not None else tool_call.function.arguments
    print(f"[tool] {name}({shown}) -> {result}")
    return {
        "role": "tool",
        "tool_call_id": tool_call.id,
        "content": json.dumps(result, ensure_ascii=False),
    }


def ask_model(messages):
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            return client.chat.completions.create(
                model=MODEL,
                messages=messages,
                tools=TOOL_SCHEMAS,
                reasoning_effort="none",
            )
        except TEMPORARY_ERRORS as error:
            print(f"[api retry] {type(error).__name__} (attempt {attempt}/{MAX_ATTEMPTS})")
            if attempt == MAX_ATTEMPTS:
                raise
            time.sleep(RETRY_DELAY)


def run_agent_steps(message):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": message},
    ]

    for _ in range(MAX_STEPS):
        try:
            response = ask_model(messages)
        except OpenAIError as error:
            print(f"[api error] {type(error).__name__}")
            return API_ERROR_MESSAGE

        reply = response.choices[0].message

        if not reply.tool_calls:
            if not reply.content or not reply.content.strip():
                return EMPTY_REPLY_MESSAGE
            return reply.content

        messages.append(reply)
        for tool_call in reply.tool_calls:
            messages.append(run_tool_call(tool_call))

    return STEP_LIMIT_MESSAGE


def run_agent(message):
    check = validate_user_message(message)
    if "error" in check:
        return check["error"]

    try:
        return run_agent_steps(message)
    except Exception as error:
        print(f"[error] {type(error).__name__}")
        return UNEXPECTED_ERROR_MESSAGE


def main():
    print("Finly: Hi! Ask me about your spending and budgets. Type 'exit' to quit.")
    while True:
        try:
            question = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not question:
            continue
        if question.lower() == "exit":
            break

        print("Finly:", run_agent(question))

    print("Finly: Bye!")


if __name__ == "__main__":
    main()