"""Tests for scripts/extract_doc_section.py (per-URL section extraction template)."""

from __future__ import annotations

import extract_doc_section as eds

BASE_URL = "https://example.com/docs/"


def test_parse_sections_splits_on_heading_source_pairs(fixtures_dir):
    text = (fixtures_dir / "sample_llms_full.txt").read_text(encoding="utf-8")
    sections = eds.parse_sections(text)

    assert set(sections) == {
        "https://example.com/docs/quickstart",
        "https://example.com/docs/guides/auth",
        "https://example.com/docs/reference/api",
    }
    title, source, body = sections["https://example.com/docs/guides/auth"]
    assert title == "Authentication"
    assert "ERROR_CODE_401" in body


def test_resolve_url_from_slug_and_full_url_and_strips_md_suffix():
    assert eds.resolve_url("quickstart", BASE_URL) == "https://example.com/docs/quickstart"
    assert eds.resolve_url("guides/auth.md", BASE_URL) == "https://example.com/docs/guides/auth"
    assert eds.resolve_url("https://other.example.com/x", BASE_URL) == "https://other.example.com/x"


def test_slug_from_url_keeps_full_path_to_avoid_collisions():
    slug_a = eds.slug_from_url("https://example.com/docs/client-sdks/go/README", BASE_URL)
    slug_b = eds.slug_from_url("https://example.com/docs/client-sdks/python/README", BASE_URL)
    assert slug_a != slug_b
    assert slug_a == "client-sdks__go__README"
    assert slug_b == "client-sdks__python__README"


def test_main_extracts_known_pages_and_writes_full_text(
    fixtures_dir, tmp_path, monkeypatch, capsys
):
    output_dir = tmp_path / "temp"
    monkeypatch.setattr(
        "sys.argv",
        [
            "extract_doc_section.py",
            "quickstart",
            "--input",
            str(fixtures_dir / "sample_llms_full.txt"),
            "--base-url",
            BASE_URL,
            "--output-dir",
            str(output_dir),
            "--no-summarize",
        ],
    )
    eds.main()

    out_file = output_dir / "quickstart.txt"
    assert out_file.is_file()
    text = out_file.read_text(encoding="utf-8")
    assert "# Quickstart" in text
    assert "ERROR_CODE_100" in text
    assert f"Wrote {out_file}" in capsys.readouterr().out


def test_main_reports_unknown_url(fixtures_dir, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(
        "sys.argv",
        [
            "extract_doc_section.py",
            "no-such-page",
            "--input",
            str(fixtures_dir / "sample_llms_full.txt"),
            "--base-url",
            BASE_URL,
            "--output-dir",
            str(tmp_path / "temp"),
        ],
    )
    eds.main()
    assert "Not found: https://example.com/docs/no-such-page" in capsys.readouterr().out


def _extract_argv(fixtures_dir, output_dir, *extra: str) -> list[str]:
    return [
        "extract_doc_section.py",
        "guides/auth",
        "--input",
        str(fixtures_dir / "sample_llms_full.txt"),
        "--base-url",
        BASE_URL,
        "--output-dir",
        str(output_dir),
        "--summarize-threshold",
        "10",
        *extra,
    ]


def test_main_does_not_summarize_by_default(fixtures_dir, tmp_path, monkeypatch, capsys):
    output_dir = tmp_path / "temp"

    def fail_if_called(model, title, source, body):
        raise AssertionError("aim must not be called unless --summarize is set")

    monkeypatch.setattr(eds, "summarize_via_aim", fail_if_called)
    monkeypatch.setattr("sys.argv", _extract_argv(fixtures_dir, output_dir))
    eds.main()

    assert (output_dir / "guides__auth.txt").is_file()
    assert not (output_dir / "guides__auth.summary.md").exists()
    assert "calling aim" not in capsys.readouterr().out


def test_main_summarizes_when_requested_and_body_exceeds_threshold(
    fixtures_dir, tmp_path, monkeypatch, capsys
):
    output_dir = tmp_path / "temp"
    seen = {}

    def fake_summarize(model, title, source, body):
        seen["model"] = model
        return "SHORT SUMMARY TEXT"

    monkeypatch.setattr(eds, "summarize_via_aim", fake_summarize)
    monkeypatch.setattr("sys.argv", _extract_argv(fixtures_dir, output_dir, "--summarize"))
    eds.main()

    full_text_path = output_dir / "guides__auth.txt"
    summary_path = output_dir / "guides__auth.summary.md"
    assert full_text_path.is_file()
    assert summary_path.is_file()
    assert seen["model"] is None

    summary_text = summary_path.read_text(encoding="utf-8")
    assert "SHORT SUMMARY TEXT" in summary_text
    assert f"full_text: {full_text_path.name}" in summary_text
    assert "summarized_by: extract_doc_section.py (aim)" in summary_text
    assert "--model" not in summary_text

    out = capsys.readouterr().out
    assert "calling aim to summarize" in out
    assert "--model" not in out
    assert str(full_text_path) in out


def test_main_passes_model_only_when_set(fixtures_dir, tmp_path, monkeypatch, capsys):
    output_dir = tmp_path / "temp"
    seen = {}

    def fake_summarize(model, title, source, body):
        seen["model"] = model
        return "SHORT SUMMARY TEXT"

    monkeypatch.setattr(eds, "summarize_via_aim", fake_summarize)
    monkeypatch.setattr(
        "sys.argv",
        _extract_argv(fixtures_dir, output_dir, "--summarize", "--model", "caller-picked"),
    )
    eds.main()

    assert seen["model"] == "caller-picked"
    out = capsys.readouterr().out
    assert "calling aim --model caller-picked" in out


def test_main_no_summarize_wins_over_summarize(fixtures_dir, tmp_path, monkeypatch, capsys):
    output_dir = tmp_path / "temp"

    def fail_if_called(model, title, source, body):
        raise AssertionError("aim must not be called when --no-summarize is set")

    monkeypatch.setattr(eds, "summarize_via_aim", fail_if_called)
    monkeypatch.setattr(
        "sys.argv",
        _extract_argv(fixtures_dir, output_dir, "--summarize", "--no-summarize"),
    )
    eds.main()
    assert not (output_dir / "guides__auth.summary.md").exists()
    assert "calling aim" not in capsys.readouterr().out


def test_main_prints_call_before_summarize_failure(fixtures_dir, tmp_path, monkeypatch, capsys):
    output_dir = tmp_path / "temp"
    announced = {}

    def failing_summarize(model, title, source, body):
        announced["out"] = capsys.readouterr().out
        raise RuntimeError("aim is not on PATH. Install it from the aim README, then retry.")

    monkeypatch.setattr(eds, "summarize_via_aim", failing_summarize)
    monkeypatch.setattr(
        "sys.argv",
        [
            "extract_doc_section.py",
            "reference/api",
            "--input",
            str(fixtures_dir / "sample_llms_full.txt"),
            "--base-url",
            BASE_URL,
            "--output-dir",
            str(output_dir),
            "--summarize-threshold",
            "10",
            "--summarize",
        ],
    )
    eds.main()

    assert "calling aim" in announced["out"]
    assert (output_dir / "reference__api.txt").is_file()
    assert not (output_dir / "reference__api.summary.md").exists()
    assert "WARNING: summarization failed" in capsys.readouterr().err


def test_aim_argv_omits_model_unless_set():
    assert eds.aim_argv(None) == ["aim"]
    assert eds.aim_argv("") == ["aim"]
    assert eds.aim_argv("caller-picked") == ["aim", "--model", "caller-picked"]


def test_aim_failure_line_distinguishes_causes_without_usage():
    usage = (
        "usage: aim [-h] [--model {a,b}]\n"
        "aim: error: argument --model: invalid choice: 'nope' (choose from 'a', 'b')\n"
    )
    invalid = eds.aim_failure_line(usage)
    assert "aim --list-models" in invalid
    assert "usage:" not in invalid
    assert "choose from" not in invalid

    missing_key = eds.aim_failure_line("OPENROUTER_API_KEY が解決できません。\n")
    assert "OPENROUTER_API_KEY" in missing_key
    assert "Set it" in missing_key

    assert "aim README" in eds.aim_failure_line("some other failure")


def test_summarize_via_aim_maps_missing_binary_and_hides_stderr(monkeypatch):
    def missing(*args, **kwargs):
        raise FileNotFoundError

    monkeypatch.setattr(eds.subprocess, "run", missing)
    try:
        eds.summarize_via_aim(None, "t", "https://example.com", "body")
    except RuntimeError as exc:
        assert "aim is not on PATH" in str(exc)
        assert "aim README" in str(exc)
    else:
        raise AssertionError("expected RuntimeError")

    class Result:
        returncode = 2
        stdout = ""
        stderr = "usage: aim\naim: error: argument --model: invalid choice: 'x' (choose from 'a')\n"

    monkeypatch.setattr(eds.subprocess, "run", lambda *args, **kwargs: Result())
    try:
        eds.summarize_via_aim("x", "t", "https://example.com", "body")
    except RuntimeError as exc:
        message = str(exc)
        assert "aim --list-models" in message
        assert "usage:" not in message
    else:
        raise AssertionError("expected RuntimeError")
