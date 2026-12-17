from validators import validate_category, validate_month, validate_tool_args, validate_user_message

def test_validate_month_accepts_correct_month():
    assert validate_month("2026-10") is True

def test_validate_month_rejects_wrong_month():
    assert validate_month("2026-13") is False
    assert validate_month("2026-9") is False
    assert validate_month("October") is False
    assert validate_month(202610) is False

def test_validate_category():
    assert validate_category("food") is True
    assert validate_category("pizza") is False

def test_validate_tool_args_rejects_bad_args():
    assert validate_tool_args("calculate_total", {"category": "food", "month": "2026-10"}) == {"valid": True}
    assert "error" in validate_tool_args("delete_data", {})
    assert "error" in validate_tool_args("get_budget", "food")
    assert "error" in validate_tool_args("get_budget", {"category": "food", "user": "admin"})
    assert validate_tool_args("calculate_total", {"month": "2026-10"}) == {"valid": True}
    assert "error" in validate_tool_args("calculate_total", {"category": "food"})
    assert "error" in validate_tool_args("get_transactions", {"month": 202610})


def test_validate_user_message():
    assert validate_user_message("How much did I spend on food?") == {"valid": True}
    assert "error" in validate_user_message("")
    assert "error" in validate_user_message("   ")
    assert "error" in validate_user_message("a" * 501)