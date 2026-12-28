# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
# ]
# ///
"""Download the Grok Build (formerly Cursor) part of the official docs index.

cursor.com/docs moved to docs.grok.com/build. docs.grok.com/llms.txt indexes every
product on that site (Grok API, Grok apps, ...), so only the entries whose URL is
under /build/ are kept, together with the headings above them. Entries are matched
by URL, not by heading, because headings get renamed more often. Each indexed URL
ends in `.md`, so WebFetch gets clean markdown directly. The site also publishes
llms-full.txt, but it covers every product and is too large to be useful here.

Standalone copy-and-adapt of skills/plugins/cc-knowledge/skills/writing-skill-web/scripts/download_web_reference.py's
freshness-check contract (source + fetched_at frontmatter, 24h default
freshness window, --force to bypass).
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

SKILL_DIR = Path(__file__).resolve().parent
DEFAULT_URL = "https://docs.grok.com/llms.txt"
BUILD_URL_PREFIX = "https://docs.grok.com/build"
DEFAULT_OUTPUT = SKILL_DIR / "output" / "llms.txt"

DEFAULT_FRESHNESS_DAYS = 1.0  # docs sites are rarely updated more often than daily
REQUEST_TIMEOUT_SECONDS = 30  # fail fast instead of hanging on a slow/dead host
FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)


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
    return response.text


def keep_build_entries(body: str) -> str:
    """Keep the /build pages and their headings; fail if there are none."""
    entry_re = re.compile(rf"^\s*- .*\]\({re.escape(BUILD_URL_PREFIX)}(?:[/.)#?])")
    blocks: list[str] = []
    heading = ""
    entries: list[str] = []

    def flush() -> None:
        if entries:
            blocks.append("\n".join(([heading, ""] if heading else []) + entries))

    for line in body.splitlines():
        if line.startswith("#"):
            flush()
            heading, entries = line, []
        elif entry_re.match(line):
            entries.append(line)
    flush()

    if not blocks:
        print(
            f"ERROR: no {BUILD_URL_PREFIX} entries in the index; keeping the previous output",
            file=sys.stderr,
        )
        raise SystemExit(1)
    return "\n\n".join(blocks) + "\n"


def write_output(path: Path, url: str, body: str) -> None:
    fetched_at = datetime.now(timezone.utc).isoformat()
    frontmatter = f"---\nsource: {url}\nfetched_at: {fetched_at}\n---\n\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(frontmatter + body, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=DEFAULT_URL, help="Fetch target (default: %(default)s)")
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Output file path (default: %(default)s)",
    )
    parser.add_argument(
        "--freshness-days",
        type=float,
        default=DEFAULT_FRESHNESS_DAYS,
        help="Skip re-fetching if the cached file is younger than this many days (default: %(default)s)",
    )
    parser.add_argument(
        "--force", action="store_true", help="Re-fetch even if the cached file is still fresh"
    )
    args = parser.parse_args()

    if not args.force:
        fetched_at = read_fetched_at(args.output)
        if fetched_at is not None:
            age = datetime.now(timezone.utc) - fetched_at
            if age < timedelta(days=args.freshness_days):
                print(
                    f"{args.output}: already fresh (fetched at {fetched_at.isoformat()}). Use --force to refetch."
                )
                return

    body = keep_build_entries(fetch(args.url))
    write_output(args.output, args.url, body)
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
