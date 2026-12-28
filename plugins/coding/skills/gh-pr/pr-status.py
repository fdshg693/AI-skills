#!/usr/bin/env python3
"""現在のブランチ・対象リポジトリ・open な PR を出す。スキルの読み込み時に実行する。

使い方: python pr-status.py
読み込み時のコマンドが失敗するとスキル自体が読み込めないので、
git リポジトリでない・remote が無い・gh が使えない場合も、理由を出して終了コード 0 で終わる。
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pr_common import (
    PrCheckError,
    configured_repo,
    current_branch,
    open_prs,
    remote_repo,
    repo_info,
    repo_name_with_owner,
)


def show() -> None:
    branch = current_branch()
    print(f"- ブランチ: {branch or '（detached HEAD）'}")
    origin_name = remote_repo("origin")
    origin = repo_info(origin_name) if origin_name else None
    if origin and not configured_repo():
        repo = origin["nameWithOwner"]
        print(f"- リポジトリ: {repo}")
        if origin["isFork"]:
            print("- origin は fork で、PR の宛先が未設定（`gh repo set-default` で決める）")
    else:
        repo = repo_name_with_owner()
        print(f"- リポジトリ（PR の宛先）: {repo}")
    head_repo = origin["nameWithOwner"] if origin else repo
    if head_repo.lower() != repo.lower():
        print(f"- push 先（origin）: {head_repo}")

    print("\n### PR一覧（現在のブランチから）\n")
    if not branch:
        print("ブランチ上にいないため、PR を検索していません")
        return
    prs = open_prs(repo, head_repo.split("/")[0], branch)
    if not prs:
        print("open な PR はありません")
    for pr in prs:
        draft = "（ドラフト）" if pr.get("draft") else ""
        print(f"PR #{pr['number']}: {pr['title']}{draft}")
        print(f"  base: {pr['base']['ref']} | 作成日: {pr['created_at']}")
        print(f"  URL: {pr['html_url']}")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        show()
    except (PrCheckError, OSError, ValueError, KeyError) as e:
        print(f"\n状態を取得できませんでした: {e}")
        print(
            "GitHub の remote があるリポジトリで実行しているか、gh が使えるかを確認してください。"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
