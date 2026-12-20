"""Download the ccusage.com llms.txt / llms-full.txt snapshots.

ccusage.com publishes a pair of VitePress-generated files:

- https://ccusage.com/llms.txt: a compact page index (title + URL + short
  description). Small enough to grep/read directly; no excerpt file.
- https://ccusage.com/llms-full.txt: a full-text dump of every docs page.
  Pages are concatenated with a repeating YAML frontmatter marker
  (`---\\nurl: /path.md\\n---`) rather than the `# Title` / `Source: URL`
  pattern used by some other sites. extract_doc_section.py is adapted for
  that VitePress marker so one page can be pulled without grepping the
  whole dump.

Output files are written to output/ next to this script, each with a YAML
frontmatter block recording its source URL and fetch time. On rerun, a file
is skipped (not re-downloaded) if it was fetched within the last 24 hours;
pass --force to overwrite regardless of age.

Usage:
    python download_ccusage_reference.py
    python download_ccusage_reference.py --force
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

SKILL_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = SKILL_DIR / "output"

TARGETS = [
    ("https://ccusage.com/llms.txt", "llms.txt"),
    ("https://ccusage.com/llms-full.txt", "llms-full.txt"),
]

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
    # llms.txt dumps are UTF-8. requests may guess ISO-8859-1 when the
    # server omits charset, which mojibakes quotes and emoji.
    response.encoding = "utf-8"
    return response.text


def write_output(path: Path, url: str, body: str) -> None:
    fetched_at = datetime.now(timezone.utc).isoformat()
    frontmatter = f"---\nsource: {url}\nfetched_at: {fetched_at}\n---\n\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(frontmatter + body, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--freshness-days",
        type=float,
        default=DEFAULT_FRESHNESS_DAYS,
        help="Skip re-fetching a file if it is younger than this many days (default: %(default)s)",
    )
    parser.add_argument(
        "--force", action="store_true", help="Re-fetch even if a cached file is still fresh"
    )
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for url, filename in TARGETS:
        path = OUTPUT_DIR / filename
        if not args.force:
            fetched_at = read_fetched_at(path)
            if fetched_at is not None:
                age = datetime.now(timezone.utc) - fetched_at
                if age < timedelta(days=args.freshness_days):
                    print(
                        f"{filename}: already fresh (fetched at {fetched_at.isoformat()}). Use --force to refetch."
                    )
                    continue

        body = fetch(url)
        write_output(path, url, body)
        print(f"Wrote {path.relative_to(SKILL_DIR)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
