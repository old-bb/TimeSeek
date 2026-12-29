"""An HTTP-only smoke run cannot report browser or pytest results."""
from scripts import check_new_features


def test_http_smoke_report_marks_unexecuted_checks():
    report = check_new_features.new_report()
    for key in ("pytest", "browser_walkthrough"):
        assert report[key]["status"] == "not_run"
        assert report[key]["command"]
        assert not {"total", "new_cases", "js_errors", "console_errors"} & report[key].keys()
    assert check_new_features.DEMO in report["browser_walkthrough"]["command"]
