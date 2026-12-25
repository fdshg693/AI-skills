import importlib.util
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "actions_report.py"


def load_module():
    spec = importlib.util.spec_from_file_location("diagnosing_actions_report", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


report = load_module()


def test_parse_target_urls_and_tokens():
    run = report.parse_target("https://github.com/acme/app/actions/runs/99/attempts/2")
    assert run.kind == "run"
    assert run.repo == "acme/app"
    assert run.run_id == "99"
    assert run.attempt == "2"
    assert run.job_id is None

    job = report.parse_target("https://github.com/acme/app/actions/runs/99/job/50")
    assert job.kind == "job"
    assert job.run_id == "99"
    assert job.job_id == "50"

    legacy = report.parse_target("https://github.com/acme/app/runs/50")
    assert legacy.kind == "job"
    assert legacy.job_id == "50"
    assert legacy.run_id is None

    pr = report.parse_target("https://github.com/acme/app/pull/12/checks?check_run_id=50")
    assert pr.kind == "job"
    assert pr.pr_number == "12"
    assert pr.job_id == "50"

    assert report.parse_target("#12").pr_number == "12"
    assert report.parse_target("run:99").kind == "run"
    assert report.parse_target(None).kind == "pr"
    assert report.parse_target(None).pr_number is None

    with pytest.raises(SystemExit):
        report.parse_target("not-a-target")


def test_parse_failed_log_strips_noise():
    text = (
        "discover\tRead release targets\t\ufeff2026-10-20T00:27:07.6159400Z error: Failed to build `pywinpty`\n"
        "discover\tRead release targets\t2026-10-20T00:26:51.9665071Z \x1b[36;1mimport json\x1b[0m\n"
        "discover\tRead release targets\t2026-10-20T00:27:07.6244995Z ##[error]Process completed with exit code 1.\n"
    )
    grouped = report.parse_failed_log(text)
    lines = grouped[("discover", "Read release targets")]
    assert lines[0] == "error: Failed to build `pywinpty`"
    assert lines[1] == "import json"
    assert lines[2] == "##[error]Process completed with exit code 1."


def test_excerpt_keeps_error_window_and_headline_skips_generic_exit():
    lines = [f"noise {index}" for index in range(30)]
    lines.append("error: Failed to build `pywinpty==3.0.5`")
    lines.extend(
        [
            "  cause: The build backend returned an error",
            "error[E0425]: cannot find function `command_ok` in this scope",
            "##[error]Process completed with exit code 1.",
        ]
    )
    excerpt, note = report.extract_excerpt(lines)
    assert "error: Failed to build `pywinpty==3.0.5`" in excerpt
    assert "error[E0425]: cannot find function `command_ok` in this scope" in excerpt
    assert note.startswith("全34行からエラー周辺")
    assert report.headline_from(lines, []) == "error: Failed to build `pywinpty==3.0.5`"


def test_classify_rollup_separates_actions_external_and_pending():
    summary = report.classify_rollup(
        [
            {
                "name": "discover",
                "status": "COMPLETED",
                "conclusion": "FAILURE",
                "workflowName": "Tool release",
                "detailsUrl": "https://github.com/acme/app/actions/runs/10/job/20",
            },
            {
                "name": "lint",
                "status": "COMPLETED",
                "conclusion": "SUCCESS",
                "workflowName": "CI",
                "detailsUrl": "https://github.com/acme/app/actions/runs/11/job/21",
            },
            {
                "name": "setup",
                "status": "COMPLETED",
                "conclusion": "SKIPPED",
                "workflowName": "CI",
                "detailsUrl": "https://github.com/acme/app/actions/runs/11/job/22",
            },
            {
                "context": "codecov",
                "state": "FAILURE",
                "targetUrl": "https://codecov.io/build",
            },
            {
                "name": "deploy",
                "status": "IN_PROGRESS",
                "conclusion": "",
                "workflowName": "Deploy",
                "detailsUrl": "https://github.com/acme/app/actions/runs/12/job/30",
            },
            {
                "name": "other",
                "status": "COMPLETED",
                "conclusion": "CANCELLED",
                "workflowName": "CI",
                "detailsUrl": "https://github.com/acme/app/actions/runs/11/job/23",
            },
        ]
    )
    assert [check.job_id for check in summary.failed_actions] == ["20"]
    assert summary.failed_actions[0].run_id == "10"
    assert summary.success_count == 1
    assert summary.skipped_count == 1
    assert len(summary.pending) == 1
    assert len(summary.cancelled) == 1
    assert any("codecov" in line for line in summary.external_failures)


def test_cancelled_only_rollup_is_fetched():
    summary = report.classify_rollup(
        [
            {
                "name": "build",
                "status": "COMPLETED",
                "conclusion": "CANCELLED",
                "workflowName": "CI",
                "detailsUrl": "https://github.com/acme/app/actions/runs/10/job/20",
            }
        ]
    )
    assert len(summary.failed_actions) == 1
    assert summary.failed_actions[0].conclusion == "cancelled"
    assert summary.cancelled == []


def test_cancelled_promoted_when_only_external_failures_exist():
    summary = report.classify_rollup(
        [
            {
                "context": "codecov",
                "state": "FAILURE",
                "targetUrl": "https://codecov.io/build",
            },
            {
                "name": "build",
                "status": "COMPLETED",
                "conclusion": "CANCELLED",
                "workflowName": "CI",
                "detailsUrl": "https://github.com/acme/app/actions/runs/10/job/20",
            },
        ]
    )
    assert [check.job_id for check in summary.failed_actions] == ["20"]
    assert summary.failed_actions[0].conclusion == "cancelled"
    assert summary.cancelled == []
    assert any("codecov" in line for line in summary.external_failures)


def test_cancelled_without_url_stays_in_cancelled():
    summary = report.classify_rollup(
        [
            {
                "name": "first",
                "status": "COMPLETED",
                "conclusion": "CANCELLED",
                "workflowName": "CI",
                "detailsUrl": "https://github.com/acme/app/actions/runs/10/job/20",
            },
            {
                "name": "no-url",
                "status": "COMPLETED",
                "conclusion": "CANCELLED",
                "workflowName": "CI",
            },
            {
                "name": "second",
                "status": "COMPLETED",
                "conclusion": "CANCELLED",
                "workflowName": "CI",
                "detailsUrl": "https://github.com/acme/app/actions/runs/10/job/21",
            },
        ]
    )
    assert [check.job_id for check in summary.failed_actions] == ["20", "21"]
    assert summary.cancelled == ["CI / no-url"]


def test_actions_error_normalized_and_timed_out_preserved():
    summary = report.classify_rollup(
        [
            {
                "name": "err-job",
                "status": "COMPLETED",
                "conclusion": "ERROR",
                "workflowName": "CI",
                "detailsUrl": "https://github.com/acme/app/actions/runs/10/job/30",
            },
            {
                "name": "slow-job",
                "status": "COMPLETED",
                "conclusion": "TIMED_OUT",
                "workflowName": "CI",
                "detailsUrl": "https://github.com/acme/app/actions/runs/10/job/31",
            },
        ]
    )
    assert [(check.job_id, check.conclusion) for check in summary.failed_actions] == [
        ("30", "failure"),
        ("31", "timed_out"),
    ]


def test_failure_without_url_and_unknown_conclusion_go_to_external():
    summary = report.classify_rollup(
        [
            {
                "name": "no-url-fail",
                "status": "COMPLETED",
                "conclusion": "FAILURE",
                "workflowName": "CI",
            },
            {
                "name": "mystery",
                "status": "COMPLETED",
                "conclusion": "STALE",
                "workflowName": "CI",
                "detailsUrl": "https://github.com/acme/app/actions/runs/10/job/40",
            },
        ]
    )
    assert summary.failed_actions == []
    assert summary.external_failures == [
        "CI / no-url-fail",
        "CI / mystery https://github.com/acme/app/actions/runs/10/job/40",
    ]


def test_empty_status_and_completed_without_conclusion():
    summary = report.classify_rollup(
        [
            {
                "name": "empty-status",
                "status": "",
                "conclusion": "",
                "workflowName": "CI",
            },
            {
                "name": "done-no-conclusion",
                "status": "COMPLETED",
                "conclusion": "",
                "workflowName": "CI",
            },
        ]
    )
    assert summary.pending == ["CI / empty-status"]
    assert summary.failed_actions == []
    assert summary.external_failures == []
    assert summary.cancelled == []
    assert summary.success_count == 0
    assert summary.skipped_count == 0


def test_external_pending_and_expected_states_are_pending():
    summary = report.classify_rollup(
        [
            {
                "context": "ext-pending",
                "state": "PENDING",
                "targetUrl": "https://example.com/pending",
            },
            {
                "context": "ext-expected",
                "state": "EXPECTED",
                "targetUrl": "https://example.com/expected",
            },
        ]
    )
    assert summary.pending == [
        "ext-pending https://example.com/pending",
        "ext-expected https://example.com/expected",
    ]
    assert summary.external_failures == []


def test_write_report_index_points_at_job_file(tmp_path):
    doc = report.JobDocument(
        workflow_name="Tool release",
        run_id="10",
        run_url="https://github.com/acme/app/actions/runs/10",
        event="push",
        head_branch="main",
        head_sha="abc",
        job_name="discover",
        job_id="20",
        job_url="https://github.com/acme/app/actions/runs/10/job/20",
        conclusion="failure",
        failed_steps=["Read release targets"],
        annotations=[
            {
                "level": "failure",
                "path": ".github",
                "line": 212,
                "message": "Process completed with exit code 1.",
            }
        ],
        step_logs=[
            (
                "Read release targets",
                [
                    "preparing",
                    "error: Failed to build `pywinpty==3.0.5`",
                    "##[error]Process completed with exit code 1.",
                ],
            )
        ],
    )
    subject = report.Subject(
        title="GitHub Actions 失敗 INDEX: Tool release", label="run10", lines=["対象: run 10"]
    )
    index_path, written = report.write_report(tmp_path, subject, [doc], report.ReportNotes())
    index = index_path.read_text(encoding="utf-8")
    assert "jobs/001_discover.md" in index
    assert "error: Failed to build `pywinpty==3.0.5`" in index
    job_file = (tmp_path / "jobs" / "001_discover.md").read_text(encoding="utf-8")
    assert "error: Failed to build `pywinpty==3.0.5`" in job_file
    assert written[0].headline.startswith("error: Failed to build")


def test_notes_for_other_jobs_counts_skip_and_lists_cancelled():
    notes = report.notes_for_other_jobs(
        [
            {
                "databaseId": 1,
                "name": "discover",
                "conclusion": "failure",
                "url": "https://example/1",
            },
            {
                "databaseId": 2,
                "name": "release",
                "conclusion": "skipped",
                "url": "https://example/2",
            },
            {
                "databaseId": 3,
                "name": "notify",
                "conclusion": "cancelled",
                "url": "https://example/3",
            },
        ],
        {"1"},
    )
    assert notes.skipped_count == 1
    assert notes.success_count == 0
    assert notes.unfetched_failures == []
    assert any("notify" in line and "cancelled" in line for line in notes.cancelled)


def test_split_markdown_breaks_on_step_heading():
    header = ["# job", ""] + ["- meta"] * 20
    step_a = ["## step: one", ""] + ["error: one"] * 200
    step_b = ["## step: two", ""] + ["error: two"] * 200
    text = "\n".join(header + step_a + step_b) + "\n"
    parts = report.split_markdown(text, max_lines=250)
    assert len(parts) == 2
    assert "## step: one" in parts[0]
    assert "## step: two" in parts[1]
    assert parts[1].startswith("（続き）")


def test_parse_target_workflow_url():
    for suffix in ("", "?query=branch%3Amain", "/badge.svg", "#top"):
        target = report.parse_target(
            f"https://github.com/acme/app/actions/workflows/ci.yml{suffix}"
        )
        assert (target.kind, target.repo, target.workflow) == ("workflow", "acme/app", "ci.yml")
    with pytest.raises(SystemExit):
        report.parse_target("https://github.com/acme/app/actions/workflows/ci.yml.bak")


def _run(run_id, conclusion, steps, status="completed"):
    return {
        "databaseId": run_id,
        "attempt": 1,
        "conclusion": conclusion,
        "status": status,
        "url": f"https://github.com/acme/app/actions/runs/{run_id}",
        "workflowName": "CI",
        "jobs": [
            {
                "databaseId": run_id * 10,
                "name": "build",
                "conclusion": conclusion,
                "steps": [{"name": name, "conclusion": value} for name, value in steps],
            }
        ],
    }


class FakeClient:
    def __init__(self, runs):
        self.runs = {str(run["databaseId"]): run for run in runs}
        self.viewed = []
        self.logged = []

    def list_runs(self, repo, workflow, limit, branch):
        self.listed = (repo, workflow, limit, branch)
        return [{k: v for k, v in run.items() if k != "jobs"} for run in self.runs.values()]

    def view_run(self, repo, run_id, attempt):
        self.viewed.append(run_id)
        return self.runs[run_id]

    def failed_log(self, repo, run_id, attempt, job_id):
        self.logged.append(run_id)
        return "build\ttest\t2026-10-20T00:27:07.6Z error: boom\n", ""

    def annotations(self, repo, job_id):
        return [], ""


def test_workflow_target_compares_runs_and_logs_latest_failure(tmp_path):
    client = FakeClient(
        [
            _run(5, "", [], status="in_progress"),
            _run(4, "success", [("setup", "success"), ("cache", "success"), ("test", "success")]),
            _run(3, "failure", [("setup", "success"), ("cache", "skipped"), ("test", "failure")]),
            _run(2, "failure", [("setup", "success"), ("cache", "skipped"), ("test", "failure")]),
        ]
    )
    target = report.parse_target("https://github.com/acme/app/actions/workflows/ci.yml")
    subject, docs, notes = report.collect(client, target, 7, "main")
    index_path, _ = report.write_report(tmp_path, subject, docs, notes)

    assert client.listed == ("acme/app", "ci.yml", 7, "main")
    assert client.viewed == ["4", "3", "2"]
    assert client.logged == ["3"]
    index = index_path.read_text(encoding="utf-8")
    assert "ログ未取得の失敗 run: https://github.com/acme/app/actions/runs/2" in index
    assert "未完了で除いた run: 1" in index
    compare = (tmp_path / "COMPARE.md").read_text(encoding="utf-8")
    assert "| build | cache | ok | skip | skip |" in compare
    assert "| build | test | ok | **FAIL** | **FAIL** |" in compare
    assert "| build | setup |" not in compare


def test_comparison_keeps_same_named_steps_and_marks_missing():
    compare = report.render_comparison(
        [
            _run(2, "failure", [("run", "success"), ("run", "failure"), ("new", "success")]),
            _run(1, "success", [("run", "success"), ("run", "success")]),
        ]
    )
    assert "| build | run (2) | **FAIL** | ok |" in compare
    assert "| build | run |" not in compare
    uniform = report.render_comparison([_run(1, "success", [("run", "success")])])
    assert "差はありません" in uniform


def test_workflow_options_are_rejected_for_other_targets(monkeypatch):
    monkeypatch.setattr(report, "ensure_gh_available", lambda: None)
    with pytest.raises(SystemExit, match="ワークフローの URL"):
        report.main(["run:99", "--runs", "5"])
