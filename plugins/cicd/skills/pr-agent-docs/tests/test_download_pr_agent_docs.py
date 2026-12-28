"""Tests for download_pr_agent_docs.py with `gh` replaced by a fake."""

import importlib.util
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "download_pr_agent_docs.py"


def load_module():
    spec = importlib.util.spec_from_file_location("download_pr_agent_docs", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


docs = load_module()

UPSTREAM = {
    "docs/docs/index.mdx": "---\ntitle: Home\ndescription: Start here\n---\n\nhello\n",
    "docs/docs/commands/review.md": "---\ntitle: 'Review'\n---\n\nbody\n",
    "docs/docs/commands/plain.md": "no frontmatter\n",
    "docs/docs/summary.md": "upstream toc",
    "docs/docs/img/logo.png": "binary",
    "docs/sidebars.js": "js",
    "README.md": "outside docs root",
}
EXPECTED = ["summary.md", "commands/plain.md", "commands/review.md", "index.mdx"]


def fake_gh(pages=UPSTREAM, truncated=False, fail_on=None):
    def run_gh(args, what):
        path = args[1].partition("?")[0]
        if "/git/trees/" in path:
            tree = [{"path": p, "type": "blob"} for p in pages]
            tree.append({"path": "docs/docs/folder.md", "type": "tree"})
            return json.dumps({"tree": tree, "truncated": truncated})
        repo_path = path.partition("/contents/")[2]
        if repo_path == fail_on:
            raise RuntimeError(f"gh api failed for {what}: boom")
        return pages[repo_path]

    return run_gh


def seed(output, files, age=timedelta(days=30)):
    """Write a previous snapshot: `files` are recorded in _meta.json and exist."""
    for rel in files:
        path = output / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("old", encoding="utf-8")
    meta = {"fetched_at": (datetime.now(timezone.utc) - age).isoformat(), "files": files}
    (output / "_meta.json").write_text(json.dumps(meta), encoding="utf-8")


def snapshot(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


@pytest.fixture
def output(tmp_path, monkeypatch):
    path = tmp_path / "output"
    path.mkdir()
    monkeypatch.setattr(docs, "OUTPUT_DIR", path)
    monkeypatch.setattr(docs, "run_gh", fake_gh())
    monkeypatch.setattr(sys, "argv", ["download_pr_agent_docs.py", "--force"])
    return path


def test_downloads_only_docs_and_builds_index(output):
    assert docs.main() == 0

    assert set(snapshot(output)) == {*EXPECTED, "_meta.json"}
    assert json.loads((output / "_meta.json").read_text(encoding="utf-8"))["files"] == EXPECTED
    assert (output / "index.mdx").read_text(encoding="utf-8") == UPSTREAM["docs/docs/index.mdx"]
    summary = (output / "summary.md").read_text(encoding="utf-8")
    assert "- [Home](index.mdx) — Start here\n" in summary
    assert "- [Review](commands/review.md)\n" in summary
    assert "- [plain](commands/plain.md)\n" in summary
    assert "upstream toc" not in summary


@pytest.mark.parametrize(
    "gh",
    [
        fake_gh(truncated=True),
        fake_gh(pages={"README.md": "moved"}),
        fake_gh(fail_on="docs/docs/index.mdx"),
    ],
    ids=["truncated", "no-pages", "fetch-fails-midway"],
)
def test_failure_leaves_output_untouched(output, monkeypatch, gh):
    seed(output, ["summary.md", "tools/review.md"])
    before = snapshot(output)
    monkeypatch.setattr(docs, "run_gh", gh)

    assert docs.main() == 1
    assert snapshot(output) == before


def test_removes_recorded_stale_pages_and_emptied_folders_only(output):
    seed(output, ["tools/review.md", "tools/deep/ask.md", "faq/old.md", "commands/review.md"])
    (output / "faq" / "mine.md").write_text("unrecorded", encoding="utf-8")

    assert docs.main() == 0

    assert not (output / "tools").exists()
    assert set(snapshot(output)) == {*EXPECTED, "_meta.json", "faq/mine.md"}


def test_ignores_recorded_paths_outside_output(output, tmp_path):
    outside = tmp_path / "outside.md"
    outside.write_text("keep", encoding="utf-8")
    seed(output, [])
    meta = {"files": ["../outside.md", "a/../../outside.md", str(outside), "..", ".", 3, None]}
    (output / "_meta.json").write_text(json.dumps(meta), encoding="utf-8")

    assert docs.main() == 0
    assert outside.read_text(encoding="utf-8") == "keep"


@pytest.mark.parametrize("meta", [None, "{broken", "[]", '{"files": "x"}'])
def test_missing_or_broken_meta_deletes_nothing(output, monkeypatch, meta):
    (output / "mine.md").write_text("keep", encoding="utf-8")
    if meta is not None:
        (output / "_meta.json").write_text(meta, encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["download_pr_agent_docs.py"])

    assert docs.main() == 0
    assert set(snapshot(output)) == {*EXPECTED, "_meta.json", "mine.md"}


@pytest.mark.parametrize(("age_days", "fetches"), [(6, False), (8, True)])
def test_freshness_window(output, monkeypatch, age_days, fetches):
    seed(output, ["summary.md"], age=timedelta(days=age_days))
    before = snapshot(output)
    monkeypatch.setattr(sys, "argv", ["download_pr_agent_docs.py"])

    assert docs.main() == 0
    assert (snapshot(output) != before) is fetches
