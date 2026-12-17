import logger
import tools
from tools import calculate_total, execute_tool, get_budget, get_transactions

def test_calculate_total_food_october():
    result = calculate_total("food", "2026-10")
    assert result == {
        "category": "food",
        "month": "2026-10",
        "total": 51100,
        "transaction_count": 12,
    }

def test_calculate_total_all_categories_october():
    result = calculate_total(month="2026-10")
    assert result == {
        "category": None,
        "month": "2026-10",
        "total": 289540,
        "transaction_count": 49,
    }


def test_get_budget_unknown_category():
    result = get_budget("pizza")
    assert "error" in result


def test_get_transactions_month_without_data():
    result = get_transactions("2020-03")
    assert result == {"error": "No data for 2020-03."}


def test_category_with_spaces_and_upper_case():
    result = calculate_total(" Food ", "2026-10")
    assert result["category"] == "food"
    assert result["total"] == 51100


def test_execute_tool_returns_error_when_tool_crashes(monkeypatch, tmp_path):
    def broken_tool(category):
        raise RuntimeError("disk error")

    monkeypatch.setattr(logger, "LOG_FILE", tmp_path / "tool_calls.log")
    monkeypatch.setitem(tools.TOOL_FUNCTIONS, "get_budget", broken_tool)

    result = execute_tool("get_budget", {"category": "food"})

    assert result == {"error": "Tool get_budget failed: disk error"}