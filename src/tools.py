import json
from pathlib import Path
from validators import categories_text, validate_category, validate_month, validate_tool_args
from logger import log_tool_call

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

def load_json(file_name):
    with open(DATA_DIR / file_name, encoding="utf-8") as file:
        return json.load(file)


def normalize(text):
    if isinstance(text, str):
        return text.strip().lower()
    return text


def get_transactions(month, category=None):
    month = normalize(month)
    if not validate_month(month):
        return {"error": f"Invalid month: {month}. Use the format YYYY-MM."}

    if category is not None:
        category = normalize(category)
        if not validate_category(category):
            return {"error": f"Unknown category: {category}. Valid categories: {categories_text()}."}

    try:
        transactions = load_json("transactions.json")
    except (OSError, json.JSONDecodeError):
        return {"error": "Could not read the transactions data."}

    month_items = [t for t in transactions if t["date"].startswith(month)]
    if not month_items:
        return {"error": f"No data for {month}."}

    if category is not None:
        month_items = [t for t in month_items if t["category"] == category]

    return {
        "month": month,
        "category": category,
        "count": len(month_items),
        "transactions": month_items,
    }


def calculate_total(category=None, month=None):
    result = get_transactions(month, category)
    if "error" in result:
        return result

    total = sum(t["amount"] for t in result["transactions"])
    return {
        "category": result["category"],
        "month": result["month"],
        "total": total,
        "transaction_count": result["count"],
    }


def get_budget(category):
    category = normalize(category)
    if not validate_category(category):
        return {"error": f"Unknown category: {category}. Valid categories: {categories_text()}."}

    try:
        budgets = load_json("budgets.json")
    except (OSError, json.JSONDecodeError):
        return {"error": "Could not read the budgets data."}

    if category not in budgets:
        return {"error": f"Budget not found for {category}."}

    return {"category": category, "monthly_limit": budgets[category]}


CATEGORY_SCHEMA = {
    "type": "string",
    "enum": [
        "food",
        "transport",
        "rent",
        "utilities",
        "phone",
        "entertainment",
        "subscriptions",
        "education",
        "shopping",
        "health",
    ],
}

MONTH_SCHEMA = {
    "type": "string",
    "description": "Any month in the format YYYY-MM, for example 2020-03 or 2026-10. The tool returns an error if there is no data for this month.",
}

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_transactions",
            "description": "Get the list of transactions for a month, optionally for one category.",
            "parameters": {
                "type": "object",
                "properties": {
                    "month": MONTH_SCHEMA,
                    "category": CATEGORY_SCHEMA,
                },
                "required": ["month"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_total",
            "description": "Calculate the total spending in KZT in a month. With a category, the total is for this category. Without a category, the total is for all categories.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": CATEGORY_SCHEMA,
                    "month": MONTH_SCHEMA,
                },
                "required": ["month"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_budget",
            "description": "Get the monthly budget limit in KZT for one category.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": CATEGORY_SCHEMA,
                },
                "required": ["category"],
            },
        },
    },
]

TOOL_FUNCTIONS = {
    "get_transactions": get_transactions,
    "calculate_total": calculate_total,
    "get_budget": get_budget,
}


def run_tool(name, args):
    check = validate_tool_args(name, args)
    if "error" in check:
        return check

    try:
        return TOOL_FUNCTIONS[name](**args)
    except Exception as error:
        return {"error": f"Tool {name} failed: {error}"}


def execute_tool(name, args):
    result = run_tool(name, args)
    if "error" in result:
        log_tool_call(name, args, error=result["error"])
    else:
        log_tool_call(name, args, result=result)
    return result