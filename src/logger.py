import json
from datetime import datetime
from pathlib import Path

LOG_FILE = Path(__file__).resolve().parent.parent / "logs" / "tool_calls.log"


def log_tool_call(tool_name, args, result=None, error=None):
    record = {
        "time": datetime.now().isoformat(timespec="seconds"),
        "tool": tool_name,
        "args": args,
        "result": result,
        "error": error,
    }
    try:
        LOG_FILE.parent.mkdir(exist_ok=True)
        with open(LOG_FILE, "a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
    except OSError:
        pass