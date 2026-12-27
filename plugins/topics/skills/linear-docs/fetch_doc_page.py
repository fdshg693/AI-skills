# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
# ]
# ///
"""Fetch one or more Linear docs pages as Markdown.

https://linear.app serves each page as Markdown when `.md` is appended (stated
at the top of https://linear.app/llms.txt). Linear publishes no
llms-full.txt-style dump (https://linear.app/llms-full.txt is an HTML
fallback), so appending `.md` to a page URL is the body-retrieval path.

Accepted inputs: `docs/<slug>`, `developers/<slug>`, `changelog`, or an
absolute linear.app URL (trailing `.md` optional). Every page starts with a
shared "> For agents: connect to the Linear MCP server ..." blockquote line;
it is the same on every page and is stripped before saving / summarizing.

The page is written to output/temp/<name>.txt (always), where <name> is the
path with `/` replaced by `__` (docs/use-cycles -> docs__use-cycles.txt). Summarization is
off unless --summarize is passed. With --summarize, a body longer than
--summarize-threshold characters is also summarized via the `aim` CLI.
That call sends the page text to OpenRouter and can incur a charge.
--no-summarize forces full text only, which is the same as the default.
Pass --model only when the caller names a nickname.

If the full text is still inside the freshness window and --summarize is
set but the summary file is missing, the page is not fetched again; only
the summary is retried.

Run with `uv run fetch_doc_page.py` (or via `uv run webref_cli.py`).
`uv run python fetch_doc_page.py` does not read this file's PEP 723 block.

Usage:
    uv run fetch_doc_page.py docs/triage
    uv run fetch_doc_page.py docs/triage developers/graphql
    uv run fetch_doc_page.py https://linear.app/docs/mcp.md
    uv run fetch_doc_page.py changelog --no-summarize
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import requests

SKILL_DIR = Path(__file__).resolve().parent
DEFAULT_BASE_URL = "https://linear.app/"
DEFAULT_OUTPUT_DIR = SKILL_DIR / "output" / "temp"

# One Linear docs page is 5-20 KB; 6000 is the writing-skill-web default that
# keeps one page + prompt inside a typical model context.
DEFAULT_SUMMARIZE_THRESHOLD_CHARS = 6000
DEFAULT_FRESHNESS_DAYS = 1.0
REQUEST_TIMEOUT_SECONDS = 60
FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
# Shared agent notice at the top of every linear.app .md page; not page content.
AGENT_NOTICE_PREFIX = "> For agents:"

SUMMARIZE_PROMPT_TEMPLATE = (
    "Summarize the following documentation page for a developer who needs to "
    "act on it. Preserve concrete facts: code samples, commands, config keys, "
    "parameter names/types, defaults, and caveats/warnings. Omit marketing "
    "language and repetition. Do not invent information that isn't in the "
    "source.\n\n# {title}\nSource: {source}\n\n{body}"
)


def markdown_url(url_or_slug: str, base_url: str) -> str:
    raw = url_or_slug.strip()
    if raw.startswith("http://") or raw.startswith("https://"):
        url = raw
    else:
        url = base_url.rstrip("/") + "/" + raw.lstrip("/")
    # Drop query/fragment (?from=llms-txt etc.) so appending `.md` stays valid.
    parts = urlsplit(url)
    url = urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))
    if url.endswith(".html"):
        url = url[: -len(".html")]
    if not url.endswith(".md"):
        url = url + ".md"
    return url


def slug_from_url(url: str, base_url: str) -> str:
    """Filename-safe slug that keeps the full path, not just the last segment."""
    rel = url[len(base_url) :] if url.startswith(base_url) else url.rsplit("://", 1)[-1]
    if rel.endswith(".md"):
        rel = rel[: -len(".md")]
    return rel.strip("/").replace("/", "__")


def canonical_source(md_url: str) -> str:
    if md_url.endswith(".md"):
        return md_url[: -len(".md")]
    return md_url


def read_fetched_at(path: Path) -> datetime | None:
    if not path.is_file():
        return None
    match = FRONTMATTER_RE.match(path.read_text(encoding="utf-8"))
    if not match:
        return None
    for line in match.group(1).splitlines():
        key, _, value = line.partition(":")
        if key.strip() == "fetched_at":
            try:
                return datetime.fromisoformat(value.strip())
            except ValueError:
                return None
    return None


def fetch(url: str) -> str:
    try:
        response = requests.get(url, timeout=REQUEST_TIMEOUT_SECONDS)
        response.raise_for_status()
    except requests.RequestException as exc:
        print(f"ERROR: failed to fetch {url}: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    response.encoding = "utf-8"
    return response.text


def strip_agent_notice(body: str) -> str:
    """Drop the shared "> For agents: ..." line(s) that precede the page title."""
    lines = body.lstrip(chr(0xFEFF)).splitlines()
    i = 0
    while i < len(lines) and (not lines[i].strip() or lines[i].startswith(AGENT_NOTICE_PREFIX)):
        i += 1
    if i == 0 or not any(line.startswith(AGENT_NOTICE_PREFIX) for line in lines[:i]):
        return body
    return "\n".join(lines[i:]) + "\n"


def title_from_body(body: str) -> str:
    for line in body.splitlines():
        stripped = line.strip()
        if stripped.startswith("title:"):
            return stripped[len("title:") :].strip().strip('"').strip("'")
        if stripped.startswith("# "):
            return stripped[2:].strip().strip("`")
    return "(untitled)"


def aim_argv(model: str | None) -> list[str]:
    """Build the aim command. ``--model`` is included only when the caller set one."""
    argv = ["aim"]
    if model:
        argv.extend(["--model", model])
    return argv


def aim_invocation_label(model: str | None) -> str:
    if model:
        return f"aim --model {model}"
    return "aim"


def aim_failure_line(stderr: str) -> str:
    """One next step. Do not paste aim's own message into the warning."""
    text = stderr or ""
    if "OPENROUTER_API_KEY" in text:
        return "OPENROUTER_API_KEY is missing or empty. Set it, then retry."
    if "未知のモデル略記です" in text or (
        "モデル略記 '" in text and "は無効化 (enable: false) されています" in text
    ):
        return (
            "aim rejected --model: that nickname is unknown or disabled. "
            "Run `aim --list-models` and pass one of those nicknames."
        )
    return "aim failed. See the aim README, then retry."


def cached_page_body(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    match = FRONTMATTER_RE.match(text)
    if match is None:
        return text
    return text[match.end() :].lstrip("\n")


def summary_requested(args: argparse.Namespace) -> bool:
    return bool(args.summarize) and not args.no_summarize


def summarize_via_aim(model: str | None, title: str, source: str, body: str) -> str:
    prompt = SUMMARIZE_PROMPT_TEMPLATE.format(title=title, source=source, body=body)
    try:
        result = subprocess.run(
            aim_argv(model),
            input=prompt,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
    except FileNotFoundError:
        raise RuntimeError(
            "aim is not on PATH. Install it from the aim README, then retry."
        ) from None
    if result.returncode != 0:
        raise RuntimeError(aim_failure_line(result.stderr))
    return result.stdout.strip()


def write_summary(
    args: argparse.Namespace,
    out_path: Path,
    slug: str,
    title: str,
    source: str,
    body: str,
    *,
    announce_full_text: bool = True,
) -> None:
    if announce_full_text:
        print(f"Wrote full text ({len(body)} chars) -> {out_path}", flush=True)
        print(f"Source: {source}", flush=True)
    print(
        "Body exceeds --summarize-threshold "
        f"({args.summarize_threshold} chars); "
        f"calling {aim_invocation_label(args.model)} to summarize ...",
        flush=True,
    )
    try:
        summary = summarize_via_aim(args.model, title, source, body)
    except RuntimeError as exc:
        print(
            f"WARNING: summarization failed ({exc}). Use the full text above.",
            file=sys.stderr,
            flush=True,
        )
        return

    summary_path = args.output_dir / f"{slug}.summary.md"
    summary_path.write_text(
        "\n".join(
            [
                "---",
                f"source: {source}",
                f"title: {title}",
                f"original_length_chars: {len(body)}",
                f"full_text: {out_path.name}",
                f"summarized_at: {datetime.now(timezone.utc).isoformat()}",
                f"summarized_by: {Path(__file__).name} ({aim_invocation_label(args.model)})",
                "---",
                "",
                summary,
                "",
            ]
        ),
        encoding="utf-8",
    )
    print(f"Wrote summary -> {summary_path}")
    print(f"(full text for verification if needed -> {out_path})")


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "urls",
        nargs="+",
        help="Page URL(s) or path(s), e.g. 'docs/triage', 'developers/graphql', 'changelog' (trailing .md optional)",
    )
    parser.add_argument(
        "--base-url",
        default=DEFAULT_BASE_URL,
        help="Site origin used to resolve slugs (default: %(default)s)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory to write fetched pages to (default: %(default)s)",
    )
    parser.add_argument(
        "--freshness-days",
        type=float,
        default=DEFAULT_FRESHNESS_DAYS,
        help="Skip re-fetching a page if its cache is younger than this many days (default: %(default)s)",
    )
    parser.add_argument(
        "--force", action="store_true", help="Re-fetch even if a cached page is still fresh"
    )
    parser.add_argument(
        "--summarize-threshold",
        type=int,
        default=DEFAULT_SUMMARIZE_THRESHOLD_CHARS,
        help="With --summarize, summarize bodies longer than this many characters (default: %(default)s)",
    )
    parser.add_argument(
        "--summarize",
        action="store_true",
        help="Summarize bodies over --summarize-threshold via aim. Off by default.",
    )
    parser.add_argument(
        "--model",
        default=None,
        help="Nickname passed to aim as --model. Omit to use aim's own default.",
    )
    parser.add_argument(
        "--no-summarize",
        action="store_true",
        help="Write full text only. Same as the default; kept for existing invocations.",
    )
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)

    for raw in args.urls:
        md_url = markdown_url(raw, args.base_url)
        source = canonical_source(md_url)
        slug = slug_from_url(md_url, args.base_url)
        out_path = args.output_dir / f"{slug}.txt"

        if not args.force:
            fetched_at = read_fetched_at(out_path)
            if fetched_at is not None:
                age = datetime.now(timezone.utc) - fetched_at
                if age < timedelta(days=args.freshness_days):
                    summary_path = args.output_dir / f"{slug}.summary.md"
                    cached = cached_page_body(out_path)
                    if (
                        summary_requested(args)
                        and not summary_path.is_file()
                        and len(cached) > args.summarize_threshold
                    ):
                        print(
                            f"{out_path}: full text is fresh "
                            f"(fetched at {fetched_at.isoformat()}). "
                            "Retrying the summary only."
                        )
                        write_summary(
                            args,
                            out_path,
                            slug,
                            title_from_body(cached),
                            source,
                            cached,
                            announce_full_text=False,
                        )
                        continue
                    print(
                        f"{out_path}: already fresh (fetched at {fetched_at.isoformat()}). Use --force to refetch."
                    )
                    continue

        body = strip_agent_notice(fetch(md_url))
        title = title_from_body(body)
        fetched_at = datetime.now(timezone.utc).isoformat()
        out_path.write_text(
            f"---\nsource: {source}\nfetched_at: {fetched_at}\n---\n\n{body}",
            encoding="utf-8",
            newline="\n",
        )

        if not summary_requested(args) or len(body) <= args.summarize_threshold:
            print(f"Wrote {out_path} ({len(body)} chars)\nSource: {source}")
            continue

        write_summary(args, out_path, slug, title, source, body)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
