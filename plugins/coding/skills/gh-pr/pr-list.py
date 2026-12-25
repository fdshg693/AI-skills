#!/usr/bin/env python3
"""現在のブランチから出ている OPEN な PR を一覧する。

使い方:
  python pr-list.py [-R OWNER/REPO]

SKILL.md の読み込み時に実行する。シェルで書くとブランチ名を渡すコマンド置換 $(...) が要り、
通常の権限モードでは事前に検査できずにスキルの読み込みが止まるので、スクリプトにしている。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pr_common import current_branch, run_cli, run_json, set_repo

FIELDS = "number,title,state,url,createdAt,reviewDecision,baseRefName"


def main() -> int:
    # Windows でパイプに出すと既定の文字コードが UTF-8 にならない
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(prog="pr-list.py")
    parser.add_argument("-R", "--repo", metavar="OWNER/REPO")
    args = parser.parse_args()
    set_repo(args.repo)

    branch = current_branch()
    if not branch:
        print("現在のブランチを特定できません（detached HEAD?）", file=sys.stderr)
        return 1

    prs = run_json(["gh", "pr", "list", "--head", branch, "--state", "open", "--json", FIELDS])
    if not prs:
        print("OPEN な PR はありません")
    for pr in prs:
        print(f"PR #{pr['number']}: {pr['title']}")
        print(
            f"  base: {pr['baseRefName']} | 状態: {pr['state']}"
            f" | レビュー: {pr['reviewDecision'] or '未レビュー'}"
        )
        print(f"  URL: {pr['url']}")
        print(f"  作成日: {pr['createdAt']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_cli(main))
