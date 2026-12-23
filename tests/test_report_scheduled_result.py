import importlib.util
import json
from pathlib import Path

import pytest

SCRIPT_PATH = Path(__file__).resolve().parent.parent / "scripts/report_scheduled_result.py"
spec = importlib.util.spec_from_file_location("report_scheduled_result", SCRIPT_PATH)
reporter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reporter)

TITLE = "Scheduled workflow failing: Nightly"


def is_lookup(args):
    # The creator filter must stay: it is what stops other people's issues from matching.
    return args[0] == "api" and args[1].startswith("repos/o/r/issues?") and "creator=github-actions%5Bbot%5D" in args[1]


@pytest.fixture
def run_report(monkeypatch):
    def run(result, issues=(), head="abc", detail=""):
        calls = []

        def fake_gh(*args):
            calls.append(args)
            if is_lookup(args):
                return json.dumps(list(issues))
            return head if args[0] == "api" else ""

        monkeypatch.setattr(reporter, "gh", fake_gh)
        reporter.report("Nightly", result, "abc", "https://run", "o/r", "owner", detail)
        return [call for call in calls if not is_lookup(call)]

    return run


@pytest.mark.parametrize("result", ["failure", "cancelled"])
def test_opens_assigned_issue_when_not_successful(run_report, result):
    (call,) = run_report(result, detail="update available")
    assert call[:4] == ("issue", "create", "--title", TITLE)
    assert call[-2:] == ("--assignee", "owner")
    body = call[call.index("--body") + 1]
    assert all(text in body for text in (result, "abc", "https://run", "update available"))


def test_updates_the_open_issue_instead_of_adding_another(run_report):
    (call,) = run_report("failure", [{"number": 7, "title": TITLE}])
    assert call[:3] == ("issue", "edit", "7")


def test_ignores_issues_for_other_workflows(run_report):
    (call,) = run_report("failure", [{"number": 7, "title": TITLE + " extra"}])
    assert call[:2] == ("issue", "create")


def test_success_closes_issue_when_commit_is_head_of_main(run_report):
    calls = run_report("success", [{"number": 7, "title": TITLE}])
    assert calls[-1][:3] == ("issue", "close", "7")


def test_success_on_an_old_commit_leaves_issue_open(run_report):
    calls = run_report("success", [{"number": 7, "title": TITLE}], head="newer")
    assert [call[0] for call in calls] == ["api"]


def test_success_without_an_issue_does_nothing(run_report):
    assert run_report("success") == []
