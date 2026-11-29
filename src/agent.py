import json
import os

from dotenv import load_dotenv
from openai import OpenAI

from tools import TOOL_SCHEMAS, execute_tool

load_dotenv()

client = OpenAI(api_key=os.getenv("LLM_API_KEY"))
MODEL = os.getenv("LLM_MODEL")

SYSTEM_PROMPT = (
    "You are Finly, a personal finance assistant for students. "
    "Use the tools to get spending and budget data. "
    "Answer only from the tool results. Never invent numbers. "
    "The currency is KZT. Months use the format YYYY-MM. "
    "If the user does not give a year, use 2026. "
    "If a tool returns an error, explain it to the user in simple words. "
    "If the question does not need data, answer without tools."
)


def run_agent(message):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": message},
    ]

    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=TOOL_SCHEMAS,
        reasoning_effort="none",
    )
    reply = response.choices[0].message

    if not reply.tool_calls:
        return reply.content

    messages.append(reply)
    for tool_call in reply.tool_calls:
        name = tool_call.function.name
        args = json.loads(tool_call.function.arguments)
        result = execute_tool(name, args)
        print(f"[tool] {name}({args}) -> {result}")
        messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result, ensure_ascii=False),
            }
        )

    final = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=TOOL_SCHEMAS,
        tool_choice="none",
        reasoning_effort="none",
    )
    return final.choices[0].message.content


def main():
    question = input("You: ")
    answer = run_agent(question)
    print("Finly:", answer)


if __name__ == "__main__":
    main()