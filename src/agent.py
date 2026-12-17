import json
import os
import time

from dotenv import load_dotenv
from openai import APIConnectionError, AuthenticationError, InternalServerError, OpenAI, OpenAIError, RateLimitError

from logger import log_tool_call
from tools import TOOL_SCHEMAS, execute_tool
from validators import validate_user_message

load_dotenv()

client = None
MODEL = os.getenv("LLM_MODEL")

MAX_STEPS = 5
MAX_HISTORY_PAIRS = 5
MAX_ATTEMPTS = 3
RETRY_DELAY = 1
TEMPORARY_ERRORS = (APIConnectionError, RateLimitError, InternalServerError)

API_ERROR_MESSAGE = "Sorry, the AI service is not available now. Please try again later."
STEP_LIMIT_MESSAGE = "Sorry, I could not finish this request. Please try a simpler question."
EMPTY_REPLY_MESSAGE = "Sorry, I could not answer. Please try again."
UNEXPECTED_ERROR_MESSAGE = "Sorry, something went wrong. Please try again."
AUTH_ERROR_MESSAGE = "Sorry, the API key is not valid. Please check LLM_API_KEY in the .env file."
MISSING_KEY_MESSAGE = "LLM_API_KEY is missing. Please add your API key to the .env file."
MISSING_MODEL_MESSAGE = "LLM_MODEL is missing. Please add the model name to the .env file, for example gpt-5.6-luna."
ERROR_MESSAGES = {
    API_ERROR_MESSAGE,
    STEP_LIMIT_MESSAGE,
    EMPTY_REPLY_MESSAGE,
    UNEXPECTED_ERROR_MESSAGE,
    AUTH_ERROR_MESSAGE,
}

SYSTEM_PROMPT = (
    "You are Finly, a personal finance assistant for students. "
    "Always answer in English. "
    "Use the tools to get spending and budget data. "
    "For every question about spending, transactions, or budgets, call a tool. "
    "You do not know which months have data. Only the tool knows. "
    "If the user gives a year, use exactly that year, even if it is old. "
    "If the user does not give a year, use 2026. "
    "Answer only from the tool results. Never invent numbers or rules. "
    "Never add up amounts yourself. For any total, call calculate_total. "
    "For the total of all categories, call calculate_total without a category. "
    "The currency is KZT. Months use the format YYYY-MM. "
    "If a tool returns an error, explain it to the user in simple words. "
    "If the error has a list of valid categories, show this list to the user. "
    "Use the previous messages to understand short follow-up questions. "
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


def check_config():
    if not os.getenv("LLM_API_KEY", "").strip():
        return MISSING_KEY_MESSAGE
    if not MODEL or not MODEL.strip():
        return MISSING_MODEL_MESSAGE
    return None


def get_client():
    global client
    if client is None:
        client = OpenAI(api_key=os.getenv("LLM_API_KEY"), max_retries=0)
    return client


def ask_model(messages):
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            return get_client().chat.completions.create(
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


def remember(history, question, answer):
    history.append({"role": "user", "content": question})
    history.append({"role": "assistant", "content": answer})
    del history[:-MAX_HISTORY_PAIRS * 2]


def run_agent_steps(message, history):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        *history,
        {"role": "user", "content": message},
    ]

    for _ in range(MAX_STEPS):
        try:
            response = ask_model(messages)
        except AuthenticationError:
            print("[api error] AuthenticationError")
            return AUTH_ERROR_MESSAGE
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


def run_agent(message, history=None):
    if history is None:
        history = []

    check = validate_user_message(message)
    if "error" in check:
        return check["error"]

    try:
        answer = run_agent_steps(message, history)
    except Exception as error:
        print(f"[error] {type(error).__name__}")
        return UNEXPECTED_ERROR_MESSAGE

    if answer not in ERROR_MESSAGES:
        remember(history, message, answer)
    return answer


def main():
    error = check_config()
    if error:
        print("Finly:", error)
        return

    print("Finly: Hi! Ask me about your spending and budgets. Type 'exit' to quit.")
    history = []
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

        print("Finly:", run_agent(question, history))

    print("Finly: Bye!")


if __name__ == "__main__":
    main()