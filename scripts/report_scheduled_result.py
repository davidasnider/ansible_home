"""Keep one GitHub issue in step with the latest result of a scheduled workflow.

A failure opens an issue, or updates the one already open. A success closes it, but only when the
tested commit is still the head of main, so an old green run never stands in for a newer commit.
"""
import json
import os
import subprocess


def gh(*args):
    """Run gh and return its output. An error fails the job, so a lost report is visible."""
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout.strip()


def find_issue(repo, title):
    # Only issues opened by the workflow token count: anyone can open an issue on a public repo.
    # Uses the REST API because `gh issue list --author app/github-actions` did not find them.
    issues = json.loads(gh(
        "api", f"repos/{repo}/issues?state=open&creator=github-actions%5Bbot%5D&per_page=100",
    ))
    return next((str(issue["number"]) for issue in issues if issue["title"] == title), None)


def report(workflow, result, sha, run_url, repo, assignee, detail=""):
    title = f"Scheduled workflow failing: {workflow}"
    issue = find_issue(repo, title)

    if result == "success":
        if issue is None:
            return "passed, no open issue"
        head = gh("api", f"repos/{repo}/commits/main", "--jq", ".sha")
        if head != sha:
            return f"passed on {sha}, but main is now {head}: issue #{issue} stays open"
        gh("issue", "close", issue, "--comment", f"Passed on `{sha}`: {run_url}")
        return f"passed, closed issue #{issue}"

    body = f"The latest scheduled run did not pass.\n\n- Result: {result}\n- Commit: `{sha}`\n- Run: {run_url}\n"
    if detail:
        body += f"- Detail: {detail}\n"
    body += "\nThis issue is updated on each failure and closes when a run passes on the head of `main`.\n"

    if issue:
        gh("issue", "edit", issue, "--body", body)
        return f"failed, updated issue #{issue}"
    return "failed, opened " + gh(
        "issue", "create", "--title", title, "--body", body, "--assignee", assignee,
    )


if __name__ == "__main__":
    env = os.environ
    print(report(
        env["REPORT_WORKFLOW"], env["REPORT_RESULT"], env["REPORT_SHA"], env["REPORT_RUN_URL"],
        env["GH_REPO"], env["REPORT_ASSIGNEE"], env.get("REPORT_DETAIL", ""),
    ))
