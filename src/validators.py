import re

CATEGORIES = [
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
]

MONTH_PATTERN = re.compile(r"\d{4}-(0[1-9]|1[0-2])")

MAX_MESSAGE_LENGTH = 500


def validate_month(month):
    if not isinstance(month, str):
        return False
    return MONTH_PATTERN.fullmatch(month) is not None


def validate_category(category):
    if not isinstance(category, str):
        return False
    return category in CATEGORIES


TOOL_ARGS = {
    "get_transactions": {"required": ["month"], "optional": ["category"]},
    "calculate_total": {"required": ["category", "month"], "optional": []},
    "get_budget": {"required": ["category"], "optional": []},
}


def categories_text():
    return ", ".join(CATEGORIES)


def validate_tool_args(tool_name, args):
    if tool_name not in TOOL_ARGS:
        return {"error": f"Unknown tool: {tool_name}."}

    if not isinstance(args, dict):
        return {"error": "Tool arguments must be a JSON object."}

    spec = TOOL_ARGS[tool_name]
    allowed = spec["required"] + spec["optional"]

    extra = [key for key in args if key not in allowed]
    if extra:
        return {"error": f"Unknown arguments for {tool_name}: {', '.join(extra)}."}

    missing = [key for key in spec["required"] if args.get(key) is None]
    if missing:
        return {"error": f"Missing arguments for {tool_name}: {', '.join(missing)}."}

    for key, value in args.items():
        if value is None:
            continue
        if not isinstance(value, str):
            return {"error": f"Argument {key} must be a string."}
        clean = value.strip().lower()
        if key == "month" and not validate_month(clean):
            return {"error": f"Invalid month: {value}. Use the format YYYY-MM."}
        if key == "category" and not validate_category(clean):
            return {"error": f"Unknown category: {value}. Valid categories: {categories_text()}."}

    return {"valid": True}


def validate_user_message(message):
    if not isinstance(message, str) or not message.strip():
        return {"error": "Please type a question."}
    if len(message) > MAX_MESSAGE_LENGTH:
        return {"error": f"Your question is too long. Please use at most {MAX_MESSAGE_LENGTH} characters."}
    return {"valid": True}
