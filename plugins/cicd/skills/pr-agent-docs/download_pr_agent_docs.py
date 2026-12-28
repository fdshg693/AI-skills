# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Download PR-Agent docs (docs/docs) into output/ via `gh api`.

Pages are enumerated with the Git Trees API: every .md / .mdx file under
docs/docs. output/summary.md is an index generated here from each page's
frontmatter title/description; it is not an upstream file.

All pages are fetched before anything is written, so a failed fetch leaves the
previous snapshot intact. Pages recorded in the previous _meta.json that no
longer exist upstream are deleted; unrecorded files are left alone.

Skips the whole snapshot when output/_meta.json was written within the last
7 days unless --force is passed. Requires the `gh` CLI (authenticated for
higher rate limits; public reads work without auth).
"""

from __future__ import annotations

import argparse
import json
import posixpath
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = SKILL_DIR / "output"
META_NAME = "_meta.json"
SUMMARY_NAME = "summary.md"

REPO = "The-PR-Agent/pr-agent"
DOCS_ROOT = "docs/docs"
REF = "main"

# Docs change infrequently; a week is enough for usage/install guidance.
FRESHNESS = timedelta(days=7)
# Fail fast rather than hang on a stalled gh/network call.
GH_TIMEOUT_SECONDS = 60

DOC_EXTENSIONS = (".md", ".mdx")
FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n", re.DOTALL)


def run_gh(args: list[str], what: str) -> str:
    """Run `gh` and return stdout; raise RuntimeError on any failure."""
    try:
        result = subprocess.run(
            ["gh", *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=GH_TIMEOUT_SECONDS,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(
            "gh CLI not found on PATH. Install GitHub CLI and ensure `gh` is available."
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"gh api timed out after {GH_TIMEOUT_SECONDS}s for {what}") from exc
    if result.returncode != 0:
        err = (result.stderr or result.stdout or "").strip()
        raise RuntimeError(f"gh api failed for {what}: {err}")
    return result.stdout


def gh_raw(repo_file_path: str) -> str:
    """Fetch a single file's raw contents via `gh api` (Contents API + raw Accept)."""
    endpoint = f"repos/{REPO}/contents/{repo_file_path}?ref={REF}"
    return run_gh(["api", endpoint, "-H", "Accept: application/vnd.github.raw"], repo_file_path)


def safe_rel(path: str) -> str | None:
    """Normalize a relative path; None if it is absolute or escapes its root."""
    if "\\" in path or ":" in path or path.startswith("/"):
        return None
    norm = posixpath.normpath(path)
    if norm in (".", "..") or norm.startswith("../"):
        return None
    return norm


def list_pages() -> list[str]:
    """Return sorted doc paths relative to DOCS_ROOT; raise if incomplete or empty."""
    endpoint = f"repos/{REPO}/git/trees/{REF}?recursive=1"
    try:
        data = json.loads(run_gh(["api", endpoint], endpoint))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"gh api returned non-JSON for {endpoint}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("tree"), list):
        raise RuntimeError(f"unexpected git/trees response for {REPO}@{REF}")
    # A partial listing would make live pages look deleted upstream.
    if data.get("truncated"):
        raise RuntimeError(f"git/trees response for {REPO}@{REF} was truncated")

    prefix = f"{DOCS_ROOT}/"
    paths: set[str] = set()
    for item in data["tree"]:
        if not isinstance(item, dict) or item.get("type") != "blob":
            continue
        full = item.get("path")
        if not isinstance(full, str) or not full.startswith(prefix):
            continue
        rel = safe_rel(full[len(prefix) :])
        # summary.md is reserved for the generated index.
        if rel and rel.lower().endswith(DOC_EXTENSIONS) and rel != SUMMARY_NAME:
            paths.add(rel)
    if not paths:
        raise RuntimeError(
            f"no doc files ({', '.join(DOC_EXTENSIONS)}) under {DOCS_ROOT}; upstream may have moved"
        )
    return sorted(paths)


def parse_frontmatter_fields(body: str) -> tuple[str, str]:
    """Return (title, description) from YAML frontmatter; empty strings if absent."""
    match = FRONTMATTER_RE.match(body)
    if not match:
        return "", ""
    title = description = ""
    for line in match.group(1).splitlines():
        key, sep, value = line.partition(":")
        if not sep:
            continue
        key, value = key.strip(), value.strip().strip("'\"")
        if key == "title" and not title:
            title = value
        elif key == "description" and not description:
            description = value
    return title, description


def build_summary(bodies: dict[str, str]) -> str:
    """Build the index, grouped by first path segment (root pages first)."""
    groups: dict[str, list[str]] = {}
    for rel, body in bodies.items():
        title, description = parse_frontmatter_fields(body)
        suffix = f" — {description}" if description else ""
        group = rel.split("/", 1)[0] if "/" in rel else ""
        groups.setdefault(group, []).append(f"- [{title or Path(rel).stem}]({rel}){suffix}")

    lines = [
        "# PR-Agent docs index",
        "",
        f"Generated from `{REPO}` `{DOCS_ROOT}` (`{REF}`); not an upstream file.",
        "",
        f"Upstream: `https://github.com/{REPO}/blob/{REF}/{DOCS_ROOT}/<path>`",
        "",
    ]
    for group in sorted(groups):
        lines += [f"## {group or 'root'}", "", *groups[group], ""]
    return "\n".join(lines)


def read_fetched_at(meta_path: Path) -> datetime | None:
    try:
        data = json.loads(meta_path.read_text(encoding="utf-8"))
        fetched_at = datetime.fromisoformat(data["fetched_at"])
    except (OSError, KeyError, TypeError, ValueError):
        return None
    return fetched_at if fetched_at.tzinfo else None


def read_recorded_files(meta_path: Path) -> list[str]:
    """Paths the previous run wrote; empty if _meta.json is missing or broken."""
    try:
        data = json.loads(meta_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    files = data.get("files") if isinstance(data, dict) else None
    if not isinstance(files, list):
        return []
    # These become deletion targets, so drop anything pointing outside output/.
    return [rel for f in files if isinstance(f, str) and (rel := safe_rel(f))]


def remove_stale(output_dir: Path, recorded: list[str], keep: set[str]) -> None:
    """Delete recorded files that are gone upstream, plus folders this empties."""
    root = output_dir.resolve()
    for rel in recorded:
        path = output_dir / rel
        if rel in keep or not path.is_file() or not path.resolve().is_relative_to(root):
            continue
        path.unlink()
        print(f"  Removed stale {rel}")
        for parent in path.parents:
            if parent == output_dir or any(parent.iterdir()):
                break
            parent.rmdir()


def download_all(output_dir: Path) -> list[str]:
    print(f"Listing {REPO}@{REF}:{DOCS_ROOT} ...")
    bodies: dict[str, str] = {}
    for rel in list_pages():
        print(f"Fetching {rel} ...")
        bodies[rel] = gh_raw(f"{DOCS_ROOT}/{rel}")

    # Everything is in memory; only now touch output/.
    files = [SUMMARY_NAME, *bodies]
    meta_path = output_dir / META_NAME
    remove_stale(output_dir, read_recorded_files(meta_path), {*files, META_NAME})
    for rel, body in {SUMMARY_NAME: build_summary(bodies), **bodies}.items():
        out_path = output_dir / rel
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(body, encoding="utf-8", newline="\n")

    # Last, so an interrupted write does not look like a fresh snapshot.
    meta = {
        "source_repo": REPO,
        "ref": REF,
        "docs_root": DOCS_ROOT,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "files": files,
    }
    meta_path.write_text(
        json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"Wrote {len(files)} files to {output_dir}")
    return files


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-download even if the snapshot is still within the freshness window.",
    )
    args = parser.parse_args()

    if not args.force:
        fetched_at = read_fetched_at(OUTPUT_DIR / META_NAME)
        if fetched_at is not None:
            age = datetime.now(timezone.utc) - fetched_at
            if age < FRESHNESS:
                print(
                    f"Snapshot already fresh (fetched_at={fetched_at.isoformat()}, "
                    f"age={age}). Use --force to refetch."
                )
                return 0

    try:
        download_all(OUTPUT_DIR)
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
