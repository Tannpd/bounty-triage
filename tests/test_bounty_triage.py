import pytest
import json

def test_initial_state(direct_deploy):
    # Deploy contract and check initial count is 0
    contract = direct_deploy("contracts/bounty_triage.py", sdk_version="v0.2.16")
    assert contract.get_total_records() == 0

def test_input_validation(direct_deploy, direct_vm):
    contract = direct_deploy("contracts/bounty_triage.py", sdk_version="v0.2.16")
    
    # Test empty bug_report
    with pytest.raises(Exception) as excinfo:
        contract.triage_report("", "Guidelines")
    assert "bug_report must not be empty" in str(excinfo.value)
    
    # Test empty guidelines
    with pytest.raises(Exception) as excinfo:
        contract.triage_report("Bug report", "")
    assert "guidelines must not be empty" in str(excinfo.value)

def test_triage_report_happy_path(direct_deploy, direct_vm):
    contract = direct_deploy("contracts/bounty_triage.py", sdk_version="v0.2.16")
    
    # Mock LLM verdict
    direct_vm.mock_llm(
        r".*",
        '{"severity": "CRITICAL", "confidence": 98, "rationale": "The bug report states that saving lesson plans results in a white screen and total data loss, blocking the core educational flow."}'
    )
    
    # Execute evaluation
    contract.triage_report(
        bug_report="Sáng nay khi tôi lưu kịch bản môn Lịch sử trên hệ thống AI thì màn hình trắng xóa, tải lại trang thì mất sạch toàn bộ dữ liệu bài án.",
        guidelines="Lỗi khiến giáo viên không thể thao tác soạn bài hoặc học sinh không thể nộp bài là CRITICAL. Lỗi hiển thị sai định dạng nhưng vẫn đọc được là LOW."
    )
    
    assert contract.get_total_records() == 1
    
    # Retrieve and parse record
    record_json = contract.get_record("0")
    record = json.loads(record_json)
    
    assert record["id"] == "0"
    assert record["bug_report"] == "Sáng nay khi tôi lưu kịch bản môn Lịch sử trên hệ thống AI thì màn hình trắng xóa, tải lại trang thì mất sạch toàn bộ dữ liệu bài án."
    assert record["guidelines"] == "Lỗi khiến giáo viên không thể thao tác soạn bài hoặc học sinh không thể nộp bài là CRITICAL. Lỗi hiển thị sai định dạng nhưng vẫn đọc được là LOW."
    assert record["severity"] == "CRITICAL"
    assert record["confidence"] == 98
    assert record["rationale"] == "The bug report states that saving lesson plans results in a white screen and total data loss, blocking the core educational flow."
