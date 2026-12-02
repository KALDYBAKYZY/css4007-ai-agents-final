import json
import os

from dotenv import load_dotenv
from openai import OpenAI, OpenAIError

from logger import log_tool_call
from tools import TOOL_SCHEMAS, execute_tool

load_dotenv()

client = OpenAI(api_key=os.getenv("LLM_API_KEY"))
MODEL = os.getenv("LLM_MODEL")

MAX_STEPS = 5

API_ERROR_MESSAGE = "Sorry, the AI service is not available now. Please try again later."
STEP_LIMIT_MESSAGE = "Sorry, I could not finish this request. Please try a simpler question."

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


def run_agent(message):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": message},
    ]

    for _ in range(MAX_STEPS):
        try:
            response = client.chat.completions.create(
                model=MODEL,
                messages=messages,
                tools=TOOL_SCHEMAS,
                reasoning_effort="none",
            )
        except OpenAIError as error:
            print(f"[api error] {type(error).__name__}")
            return API_ERROR_MESSAGE

        reply = response.choices[0].message

        if not reply.tool_calls:
            return reply.content

        messages.append(reply)
        for tool_call in reply.tool_calls:
            messages.append(run_tool_call(tool_call))

    return STEP_LIMIT_MESSAGE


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